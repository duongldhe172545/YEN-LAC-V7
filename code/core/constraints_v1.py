
"""
constraints_v1.py — Constraint & Sanity Rules (Luật ràng buộc & kiểm tra hợp lý) V1.

Mục tiêu:
- Chặn/flag các trường hợp "phi lý" trước khi KPI chạy:
  - Rate > 100% vì event sai thứ tự hoặc duplicate
  - Thiếu khóa bắt buộc (house_id/job_id theo event)
  - Tiền âm, deposit > order, DSO âm (trên event payload/ledger)
- Không phá append-only:
  - Event lỗi đi vào quarantine_events.jsonl (cách ly), không làm gãy luồng.

English → Việt:
- constraint: ràng buộc
- sanity check: kiểm tra hợp lý
- quarantine: cách ly (đưa ra khỏi luồng chính)
- violation: vi phạm
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Tuple, Optional

import yaml


@dataclass
class QuarantineItem:
    reason_code: str
    reason_vi: str
    event: Dict[str, Any]


def clamp_param_ranges(params: Dict[str, Any]) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Clamp các tham số dạng tỷ lệ về [0,1] và ghi warning.

    Không tự ý "đổi ý nghĩa" tham số; chỉ clamp để demo không nổ.
    """
    warnings: List[Dict[str, Any]] = []
    out = dict(params or {})
    rate_like = [k for k in out.keys() if k.endswith("_RATE") or k.endswith("_TARGET") or k.endswith("_MIN") or k.endswith("_MAX")]
    for k in rate_like:
        try:
            v = float(out.get(k))
        except Exception:
            continue
        # chỉ clamp khi có vẻ là tỷ lệ (0..1) bằng heuristic: <=2
        if v < 0 and v > -1e6:
            warnings.append({"code": "PARAM_NEGATIVE", "param": k, "message_vi": f"Tham số {k} < 0, đã ép về 0 để demo chạy."})
            out[k] = 0.0
        if 0 <= v <= 2 and (k.endswith("_RATE") or k.endswith("_TARGET")):
            if v > 1:
                warnings.append({"code": "PARAM_GT_1", "param": k, "message_vi": f"Tham số {k} > 1, đã ép về 1 để tránh KPI >100%."})
                out[k] = 1.0
    return out, warnings


def _parse_iso(ts: str) -> datetime:
    """Parse ISO 8601 tolerant (supports 'Z'). Fail-safe returns epoch."""
    ts = (ts or "").strip()
    if not ts:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)
    if ts.endswith("Z"):
        ts = ts[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(ts)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return datetime(1970, 1, 1, tzinfo=timezone.utc)


def _load_house_state_transitions(repo_root: Path) -> Dict[str, List[Tuple[str, str]]]:
    """Load transition index: event_code -> list[(from_state, to_state)].

    Ưu tiên registry/house_state_machine.yaml trong repo root.
    """
    p = repo_root / "registry" / "house_state_machine.yaml"
    if not p.exists():
        p2 = repo_root / "demo_out" / "store" / "registry" / "house_state_machine.yaml"
        p = p2 if p2.exists() else p
    if not p.exists():
        return {}

    obj = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    idx: Dict[str, List[Tuple[str, str]]] = {}
    for t in (obj.get("transitions") or []):
        fr = str(t.get("from") or "").strip() or "SHADOW"
        to = str(t.get("to") or "").strip() or fr
        for code in (t.get("via_event_codes") or []):
            c = str(code or "").strip()
            if not c:
                continue
            idx.setdefault(c, []).append((fr, to))
    return idx


def apply_event_constraints(
    events: List[Dict[str, Any]],
    repo_root: Optional[Path] = None,
) -> Tuple[List[Dict[str, Any]], List[QuarantineItem], Dict[str, Any]]:
    """Validate tối giản:
    - house_id bắt buộc cho phần lớn event
    - idempotency_key không được trùng (duplicate → quarantine)
    - event_ts phải có (không parse sâu ở V1)
    """
    ok: List[Dict[str, Any]] = []
    q: List[QuarantineItem] = []

    trans_idx: Dict[str, List[Tuple[str, str]]] = {}
    if repo_root is not None:
        try:
            trans_idx = _load_house_state_transitions(repo_root)
        except Exception:
            trans_idx = {}

    events_sorted = sorted(
        list(events or []),
        key=lambda x: (_parse_iso(str(x.get("event_ts") or "")), str(x.get("event_log_id") or "")),
    )

    seen_idem: set[str] = set()
    state_by_house: Dict[str, str] = {}
    ordering_violations = 0

    for e in events_sorted:
        idem = str(e.get("idempotency_key") or "").strip()
        code = str(e.get("event_code") or "").strip()
        house_id = str(e.get("house_id") or "").strip()
        ts = str(e.get("event_ts") or "").strip()

        if not code.startswith("EVT_"):
            q.append(QuarantineItem("BAD_EVENT_CODE", "event_code không đúng chuẩn EVT_*", e))
            continue
        if not ts:
            q.append(QuarantineItem("MISSING_EVENT_TS", "Thiếu event_ts (thời gian xảy ra sự kiện)", e))
            continue

        # event nào cũng nên có idempotency_key
        if not idem:
            q.append(QuarantineItem("MISSING_IDEMPOTENCY", "Thiếu idempotency_key (khóa chống ghi trùng)", e))
            continue

        if idem in seen_idem:
            q.append(QuarantineItem("DUPLICATE_IDEMPOTENCY", "Trùng idempotency_key → coi là sự kiện ghi trùng, đưa vào cách ly", e))
            continue
        seen_idem.add(idem)

        # đa số event liên quan House_ID phải có house_id
        needs_house = True
        # một vài event (hiếm) có thể không gắn house_id, nhưng demo hiện không có list đó
        if needs_house and not house_id:
            q.append(QuarantineItem("MISSING_HOUSE_ID", "Thiếu house_id (ID nhà) nên không thể gắn vào state machine", e))
            continue

        # --- Quy tắc bổ sung V1 (để tránh KPI phi lý) ---
        payload = e.get("payload") or {}

        # amount sanity
        if code == "EVT_FIN_CASH_COLLECTED":
            try:
                amt = float(payload.get("cash_in_vnd") or 0)
            except Exception:
                amt = 0.0
            if amt < 0:
                q.append(QuarantineItem("NEGATIVE_CASH_IN", "cash_in_vnd âm (không hợp lệ)", e))
                continue

        # GOLDEN payload required
        if code == "EVT_VER_HOUSE_GOLDEN":
            missing = []
            for k in ("golden_batch_id", "golden_checklist_version"):
                if not str(payload.get(k) or "").strip():
                    missing.append(k)
            if missing:
                q.append(QuarantineItem(
                    "MISSING_GOLDEN_PAYLOAD",
                    f"Thiếu payload bắt buộc cho GOLDEN: {', '.join(missing)}",
                    e,
                ))
                continue

        # State machine ordering (chặn nhảy cóc) — chỉ áp dụng cho event thuộc house lifecycle
        if house_id and code in trans_idx:
            cur = state_by_house.get(house_id, "SHADOW")
            allowed = trans_idx.get(code) or []
            match = None
            for fr, to in allowed:
                if fr == cur:
                    match = (fr, to)
                    break
            if match is None:
                ordering_violations += 1
                allowed_from = sorted(set(fr for fr, _ in allowed))
                q.append(QuarantineItem(
                    "STATE_MACHINE_ORDERING",
                    f"Sự kiện {code} không hợp lệ ở state hiện tại {cur}. Allowed from={allowed_from}. (Chặn nhảy cóc)",
                    e,
                ))
                continue
            _, to = match
            state_by_house[house_id] = to

        ok.append(e)

    stats = {
        "events_in": len(events),
        "events_ok": len(ok),
        "events_quarantined": len(q),
        "duplicate_quarantined": sum(1 for x in q if x.reason_code == "DUPLICATE_IDEMPOTENCY"),
        "ordering_quarantined": ordering_violations,
    }
    return ok, q, stats


def build_consent_risk_log(
    params: Dict[str, Any],
    pending_ages_by_house_hours: Dict[str, float],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Sinh consent_risk log (DEMO) dựa trên aging và ngưỡng.

    MAX_PENDING_CONSENT_HOURS: quá giờ này mà chưa CLAIMED → rủi ro.
    MAX_UNCONSENTED_PII_RISK: kill-switch threshold (đếm dòng log).
    """
    max_pending = float(params.get("MAX_PENDING_CONSENT_HOURS", 48) or 48)
    items: List[Dict[str, Any]] = []
    for hid, age_h in pending_ages_by_house_hours.items():
        if age_h >= max_pending:
            items.append({
                "metric_code": "unconsented_pii_risk",
                "house_id": hid,
                "risk_type": "PENDING_CONSENT_TOO_LONG",
                "pending_hours": round(age_h, 2),
                "note_vi": "DEMO: Nhà đã QUALIFIED nhưng chưa CLAIMED quá ngưỡng, coi là vùng rủi ro consent/PII.",
            })

    meta = {
        "max_pending_consent_hours": max_pending,
        "risk_count": len(items),
        "kill_switch_threshold": float(params.get("MAX_UNCONSENTED_PII_RISK", 10) or 10),
    }
    return items, meta
