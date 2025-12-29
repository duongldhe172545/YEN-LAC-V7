
"""
scenario_compiler_v1.py — Scenario Compiler V1 (Trình biên dịch kịch bản).

Mục tiêu:
- Nhận Param values (từ Param Studio) → sinh:
  (1) event_log.jsonl + quarantine_events.jsonl + consent_risk.jsonl
  (2) finance_ledger.csv
  (3) snapshot store cho run (registry + master + audit)
- Mỗi lần Run tạo 1 thư mục mới, append-only; có hashchain cho event_log.

English → Việt:
- compile: biên dịch (từ tham số ra dữ liệu)
- scenario run: một lần chạy kịch bản
- snapshot: ảnh chụp trạng thái (để kiểm toán)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import os
import json
import uuid
import shutil

import pandas as pd
import yaml

from core.hash_chain import append_chain, compute_sha256_file
from core.generators.event_generator_v1 import GenContext, build_house_population, generate_events_v1
from core.generators.ledger_generator_v1 import build_finance_ledger_v1
from core.constraints_v1 import clamp_param_ranges, apply_event_constraints, build_consent_risk_log


@dataclass
class ScenarioRunResult:
    run_id: str
    store_root: Path
    report: Dict[str, Any]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _write_jsonl(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")



def _write_event_log_with_hashchain(event_log_path: Path, hashchain_path: Path, events: List[Dict[str, Any]]) -> None:
    """Ghi event_log + hashchain (append-only) cho một run.

    - event_log: ghi mới (truncate) theo danh sách events_ok.
    - hashchain: ghi mới (truncate) rồi append từng event theo hàm append_chain.
    """
    event_log_path.parent.mkdir(parents=True, exist_ok=True)
    hashchain_path.parent.mkdir(parents=True, exist_ok=True)

    # truncate hashchain
    hashchain_path.write_text("", encoding="utf-8")

    with event_log_path.open("w", encoding="utf-8") as fev:
        for e in events:
            fev.write(json.dumps(e, ensure_ascii=False) + "\n")
            append_chain(hashchain_path, e)


def _load_house_seed_rows(repo_root: Path) -> List[Dict[str, Any]]:
    """Seed rows lấy từ demo_out/store nếu có, fallback demo_inputs/hard."""
    # Prefer built store if exists
    base = repo_root / "demo_out" / "store" / "data" / "master" / "hard" / "house_master.csv"
    if base.exists():
        df = pd.read_csv(base, encoding="utf-8-sig")
        return df.to_dict(orient="records")
    demo = repo_root / "demo_inputs" / "hard" / "house_master_demo.csv"
    if demo.exists():
        df = pd.read_csv(demo, encoding="utf-8-sig")
        return df.to_dict(orient="records")
    return []


def _copy_store_skeleton(repo_root: Path, out_store_root: Path) -> None:
    """Copy registry snapshot + master tables as baseline for scenario run."""
    out_store_root.mkdir(parents=True, exist_ok=True)
    # registry snapshot
    src_reg = repo_root / "demo_out" / "store" / "registry"
    if src_reg.exists():
        shutil.copytree(src_reg, out_store_root / "registry", dirs_exist_ok=True)
    else:
        shutil.copytree(repo_root / "registry", out_store_root / "registry", dirs_exist_ok=True)

    # master tables baseline
    src_master = repo_root / "demo_out" / "store" / "data" / "master"
    if src_master.exists():
        shutil.copytree(src_master, out_store_root / "data" / "master", dirs_exist_ok=True)
    else:
        # fallback: create empty folders
        (out_store_root / "data" / "master" / "hard").mkdir(parents=True, exist_ok=True)
        (out_store_root / "data" / "master" / "soft").mkdir(parents=True, exist_ok=True)

    # audit/quarantine folders
    (out_store_root / "data" / "audit").mkdir(parents=True, exist_ok=True)
    (out_store_root / "data" / "quarantine").mkdir(parents=True, exist_ok=True)
    (out_store_root / "data" / "event_store").mkdir(parents=True, exist_ok=True)


def _compute_pending_ages_from_events(events_ok: List[Dict[str, Any]]) -> Dict[str, float]:
    """Tính pending consent aging (giờ) theo logic tương tự board_metrics:
    - Nhà QUALIFIED nhưng chưa CLAIMED.
    - Lấy thời điểm QUALIFIED gần nhất.
    """
    from ok_computer.utils.board_metrics import parse_iso

    last_qual: Dict[str, datetime] = {}
    state: Dict[str, str] = {}

    # transition map from registry stored in repo root; fallback ok
    def to_state_for(code: str) -> Optional[str]:
        if code == "EVT_VER_HOUSE_QUALIFIED":
            return "QUALIFIED"
        if code == "EVT_VER_CONSENT_OTP_VERIFIED":
            return "CLAIMED"
        if code == "EVT_FIN_CASH_COLLECTED":
            return "FINANCIAL"
        return None

    def key(e):
        return parse_iso(str(e.get("event_ts") or e.get("ingest_ts") or "1970-01-01T00:00:00+00:00"))

    for e in sorted(events_ok, key=key):
        hid = str(e.get("house_id") or "").strip()
        if not hid:
            continue
        code = str(e.get("event_code") or "")
        ts = key(e)
        to = to_state_for(code)
        if to:
            state[hid] = to
            if to == "QUALIFIED":
                last_qual[hid] = ts

    now = _utcnow()
    pending: Dict[str, float] = {}
    for hid, st in state.items():
        if st == "QUALIFIED":
            t0 = last_qual.get(hid)
            if t0:
                pending[hid] = (now - t0).total_seconds() / 3600.0
    return pending


def compile_scenario_v1(
    repo_root: Path,
    params: Dict[str, Any],
    run_label: str = "DEMO_SCENARIO",
    cap_houses: int = 5000,
) -> ScenarioRunResult:
    """Compile scenario into a new store snapshot and return run result."""
    now = _utcnow()
    run_id = f"RUN_{now.strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:8]}"

    # param clamp warnings
    params2, param_warnings = clamp_param_ranges(params)

    # seed derived from run_id hash for repeatability per run_id
    seed = int(uuid.uuid5(uuid.NAMESPACE_DNS, run_id).int % (2**32))

    # build house population
    seed_rows = _load_house_seed_rows(repo_root)
    total_houses = int(float(params2.get("TOTAL_HOUSES_IN_SCOPE", 30000) or 30000))
    houses = build_house_population(seed_rows, total_houses=total_houses, cap=cap_houses)

    # generate events
    ctx = GenContext(run_id=run_id, now_utc=now, seed=seed)
    events_raw, gen_meta = generate_events_v1(ctx, params2, houses)

    # apply constraints (quarantine duplicates/missing keys)
    events_ok, quarantined, cstats = apply_event_constraints(events_raw, repo_root=repo_root)

    # pending consent aging + consent risk log
    pending_ages = _compute_pending_ages_from_events(events_ok)
    consent_risk, consent_meta = build_consent_risk_log(params2, pending_ages)

    # ledger from OK events (financial only)
    ledger_df = build_finance_ledger_v1(events_ok, params2)

    # create scenario store
    scenario_root = repo_root / "demo_out" / "scenario_runs" / run_id
    store_root = scenario_root / "store"
    _copy_store_skeleton(repo_root, store_root)

    # overwrite house_master with generated population (DEMO)
    hm_path = store_root / "data" / "master" / "hard" / "house_master.csv"
    pd.DataFrame(houses).to_csv(hm_path, index=False, encoding="utf-8-sig")

    # write event log + hashchain
    ev_path = store_root / "data" / "event_store" / "event_log.jsonl"
    hc_path = store_root / "data" / "event_store" / "event_log_hashchain.jsonl"
    _write_event_log_with_hashchain(ev_path, hc_path, events_ok)

    # idempotency key list
    idem_path = store_root / "data" / "event_store" / "idempotency_keys.txt"
    idem_path.write_text("\n".join([str(e.get("idempotency_key") or "") for e in events_ok]), encoding="utf-8")

    # quarantine
    q_path = store_root / "data" / "quarantine" / "quarantine_events.jsonl"
    q_rows = []
    for qi in quarantined:
        q_rows.append({
            "reason_code": qi.reason_code,
            "reason_vi": qi.reason_vi,
            "event": qi.event,
        })
    _write_jsonl(q_path, q_rows)

    # consent risk
    cr_path = store_root / "data" / "audit" / "consent_risk.jsonl"
    _write_jsonl(cr_path, consent_risk)

    # ledger
    led_path = store_root / "data" / "master" / "hard" / "finance_ledger.csv"
    ledger_df.to_csv(led_path, index=False, encoding="utf-8-sig")

    # scenario report (human-friendly)
    report = {
        "run_id": run_id,
        "run_label": run_label,
        "created_at_utc": now.isoformat(),
        "is_demo": True,
        "house_count_generated": len(houses),
        "gen_meta": gen_meta,
        "constraint_stats": cstats,
        "param_warnings": param_warnings,
        "consent_meta": consent_meta,
        "pending_consent_over_threshold_count": consent_meta.get("risk_count", 0),
        "kill_switch": {
            "metric_code": "unconsented_pii_risk",
            "threshold": consent_meta.get("kill_switch_threshold"),
            "value": consent_meta.get("risk_count"),
            "is_tripped": bool(consent_meta.get("risk_count", 0) >= float(consent_meta.get("kill_switch_threshold", 1e9))),
        },
        "store_root": str(store_root),
        "store_files_sha256": {
            "event_log": compute_sha256_file(ev_path),
            "event_log_hashchain": compute_sha256_file(hc_path),
            "finance_ledger": compute_sha256_file(led_path),
            "quarantine_events": compute_sha256_file(q_path),
            "consent_risk_log": compute_sha256_file(cr_path),
        },
    }

    # append to repo-level audit/kill_switch_log.jsonl as append-only
    audit_path = repo_root / "audit" / "kill_switch_log.jsonl"
    audit_path.parent.mkdir(parents=True, exist_ok=True)
    with audit_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps({
            "ts_utc": now.isoformat(),
            "run_id": run_id,
            "metric_code": report["kill_switch"]["metric_code"],
            "value": report["kill_switch"]["value"],
            "threshold": report["kill_switch"]["threshold"],
            "is_tripped": report["kill_switch"]["is_tripped"],
            "note_vi": "DEMO: log cầu dao ngắt theo consent/PII từ Scenario Compiler V1",
        }, ensure_ascii=False) + "\n")

    # write scenario_report.json for UI
    rep_path = scenario_root / "scenario_report.json"
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    return ScenarioRunResult(run_id=run_id, store_root=store_root, report=report)
