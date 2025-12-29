
"""
event_generator_v1.py — Param → Event Generator (Bộ sinh sự kiện từ tham số) V1.

Mục tiêu:
- Tạo event_log (nhật ký sự kiện) *giả lập DEMO* từ Param Master.
- Bám trục House_ID state machine (máy trạng thái House_ID): SHADOW → QUALIFIED → CLAIMED → FINANCIAL → GOLDEN.
- Không phá nguyên tắc append-only: generator chỉ tạo dữ liệu mới cho 1 "scenario run".
- Không đổi registry/schema: sự kiện sinh ra phải hợp với registry/events.yaml ở mức cơ bản.

Ghi chú trung thực:
- Đây là bộ sinh DEMO (không phải số sản xuất thật). Các công thức sinh (probability/delay)
  là giả định kỹ thuật để demo "kéo slider → KPI đổi".
- Mục tiêu là tính nhất quán (coherence) + kiểm soát phi lý (constraints), không phải dự báo thực tế.

English → Việt:
- generator: bộ sinh
- event_log: nhật ký sự kiện
- scenario: kịch bản giả định
- knob/slider: nút gạt tham số
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple
import uuid
import random
import math


@dataclass
class GenContext:
    """Ngữ cảnh sinh dữ liệu cho một lần chạy scenario."""
    run_id: str
    now_utc: datetime
    tz_offset_hours: int = 7  # Asia/Bangkok ~ +7
    seed: int = 0


def _clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, float(x)))


def _dt_to_iso(dt: datetime, tz_offset_hours: int = 7) -> str:
    """Xuất ISO 8601 kèm offset +07:00 để đồng bộ demo."""
    # dt được coi là UTC
    local = dt.astimezone(timezone(timedelta(hours=tz_offset_hours)))
    return local.isoformat()


def _uuid() -> str:
    return str(uuid.uuid4())


def _mk_event(
    ctx: GenContext,
    *,
    event_code: str,
    event_ts_utc: datetime,
    source_batch_id: str,
    house_id: Optional[str] = None,
    job_id: Optional[str] = None,
    actor_id: str = "SIM_BOT",
    template_code: str = "A7_events_evt_star",
    idempotency_key: Optional[str] = None,
    payload: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Tạo 1 event theo schema event_log.jsonl (giống ingest output)."""
    payload = payload or {}
    # payload_json: để người đọc thấy "gói payload", đồng thời giữ các key parsed cho DSL.
    if "payload_json" not in payload:
        try:
            import json as _json
            payload["payload_json"] = _json.dumps(payload, ensure_ascii=False)
        except Exception:
            payload["payload_json"] = "{}"

    idem = idempotency_key or f"IDEM_{ctx.run_id}_{event_code}_{house_id or job_id or _uuid()}"
    ev = {
        "event_log_id": _uuid(),
        "ingest_ts": ctx.now_utc.replace(tzinfo=timezone.utc).isoformat(),
        "source_batch_id": source_batch_id,
        "event_code": event_code,
        "event_ts": _dt_to_iso(event_ts_utc, ctx.tz_offset_hours),
        "idempotency_key": idem,
        "house_id": house_id,
        "job_id": job_id,
        "actor_id": actor_id,
        "template_code": template_code,
        "event_id": f"EID_{idem}",
        "payload": payload,
    }
    return ev


def build_house_population(
    base_house_rows: List[Dict[str, Any]],
    total_houses: int,
    cap: int = 5000,
) -> List[Dict[str, Any]]:
    """Tạo danh sách house rows giả lập (DEMO).

    - Nếu base_house_rows có sẵn vài mẫu, ta clone + perturb nhẹ.
    - total_houses có thể rất lớn, ta cap để demo không nặng máy.
    """
    rows = [r for r in base_house_rows if r.get("house_id")]
    if not rows:
        rows = [{"house_id": "YLX01_H0001", "geo_unit_code": "YL_XA01", "lat": 21.12, "lng": 105.56, "roof_area_m2": 90}]
    n = int(min(max(total_houses, 1), cap))
    out: List[Dict[str, Any]] = []
    for i in range(n):
        src = rows[i % len(rows)].copy()
        hid = f"YLX01_H{i+1:04d}"
        src["house_id"] = hid
        # perturb nhẹ vị trí/diện tích (DEMO)
        try:
            src["lat"] = float(src.get("lat", 21.12)) + (i % 50) * 0.00001
            src["lng"] = float(src.get("lng", 105.56)) + (i % 50) * 0.00001
            src["roof_area_m2"] = float(src.get("roof_area_m2", 90)) * (0.85 + (i % 10) * 0.03)
        except Exception:
            pass
        src["source_batch_id"] = "SCENARIO_GENERATED"
        out.append(src)
    return out


def generate_events_v1(
    ctx: GenContext,
    params: Dict[str, Any],
    house_rows: List[Dict[str, Any]],
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Sinh events DEMO theo 1 funnel tối giản.

    Trả về:
    - events: danh sách event objects (chưa validate/quarantine)
    - meta: thống kê phụ trợ (để Explain/Delta dùng)
    """
    rng = random.Random(ctx.seed)

    # --- Lấy tham số (có clamp) ---
    pilot_days = int(params.get("PILOT_DURATION_DAYS", 90) or 90)
    # TARGET_GOLDEN_PER_MONTH = mục tiêu số House_ID lên GOLDEN mỗi tháng (DEMO)
    target_golden_per_month = float(params.get("TARGET_GOLDEN_PER_MONTH", 0) or 0)
    total_scope = float(params.get("TOTAL_HOUSES_IN_SCOPE", len(house_rows)) or len(house_rows))
    # Scale để khi cap houses trong demo thì mục tiêu GOLDEN cũng co lại (tránh "mục tiêu 1000 nhưng chỉ mô phỏng 200 nhà")
    scale = min(1.0, (len(house_rows) / max(1.0, total_scope)))
    target_golden_total = int(round(target_golden_per_month * (pilot_days / 30.0) * scale))
    golden_done = 0
    coverage = _clamp(params.get("DATA_COVERAGE_TARGET", 0.3) or 0.3, 0.0, 1.0)
    drop = _clamp(params.get("DROP_RATE_OVERALL", 0.25) or 0.25, 0.0, 1.0)
    field_err = _clamp(params.get("FIELD_DATA_ERROR_RATE", 0.05) or 0.05, 0.0, 1.0)
    photo_ok = _clamp(params.get("PHOTO_EVIDENCE_COMPLIANCE_RATE", 0.85) or 0.85, 0.0, 1.0)

    material_stockout = _clamp(params.get("MATERIAL_STOCKOUT_RATE", 0.1) or 0.1, 0.0, 1.0)
    capacity_buffer = _clamp(params.get("CAPACITY_BUFFER_RATE", 0.15) or 0.15, 0.0, 1.0)
    rework_rate = _clamp(params.get("REWORK_RATE", 0.07) or 0.07, 0.0, 1.0)
    ftr_rate = _clamp(params.get("FTR_RATE", 0.85) or 0.85, 0.0, 1.0)

    financing_take = _clamp(params.get("FINANCING_TAKE_RATE", 0.25) or 0.25, 0.0, 1.0)
    dso_days = max(0.0, float(params.get("DSO_DAYS", 10) or 10))
    payout_latency_days = max(0.0, float(params.get("PAYOUT_LATENCY_DAYS", 3) or 3))

    dup_rate = _clamp(params.get("DUPLICATE_EVENT_RATE", 0.01) or 0.01, 0.0, 0.5)

    # DEMO: Các tỷ lệ chuyển đổi nội bộ (không có trong Param Master) → suy ra từ tham số sẵn có.
    # Chỉ dùng để tạo dữ liệu nhất quán.
    p_lead_given_covered = _clamp(0.65 * (1 - drop) + 0.10 * (1 - field_err), 0.05, 0.95)
    p_qual_given_lead = _clamp(0.75 * (1 - field_err), 0.05, 0.98)
    p_claim_given_qual = _clamp(0.55 + 0.35 * photo_ok - 0.25 * field_err, 0.05, 0.99)
    p_fin_given_claim = _clamp(0.55 + 0.35 * ftr_rate - 0.30 * rework_rate - 0.10 * drop, 0.05, 0.98)

    # Giá trị đơn hàng DEMO (VND) — lấy theo diện tích mái * hệ số (không phải giá thực tế).
    price_per_m2_vnd = float(params.get("DEMO_PRICE_PER_M2_VND", 2800000) or 2800000)  # param ẩn, không phải SSOT
    deposit_rate = _clamp(0.25 + 0.35 * (1 - financing_take), 0.05, 0.70)

    base_start = ctx.now_utc - timedelta(days=pilot_days)

    events: List[Dict[str, Any]] = []
    meta = {
        "target_golden_total": target_golden_total,
        "golden_generated": golden_done,
        "pilot_days": pilot_days,
        "coverage": coverage,
        "p_lead_given_covered": round(p_lead_given_covered, 4),
        "p_qual_given_lead": round(p_qual_given_lead, 4),
        "p_claim_given_qual": round(p_claim_given_qual, 4),
        "p_fin_given_claim": round(p_fin_given_claim, 4),
        "deposit_rate": round(deposit_rate, 4),
        "price_per_m2_vnd": price_per_m2_vnd,
    }

    for i, h in enumerate(house_rows):
        hid = str(h.get("house_id") or "").strip()
        if not hid:
            continue

        # 1) COVERAGE: có "dấu chân" House_ID chưa?
        covered = rng.random() < coverage
        if not covered:
            continue

        # time anchors
        t_disc = base_start + timedelta(days=rng.random() * (pilot_days * 0.70))
        # SHADOW (discovery)
        events.append(_mk_event(ctx, event_code="EVT_DISC_DRONE_SCAN_CREATED", event_ts_utc=t_disc, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                payload={"scan_quality": "OK", "house_id": hid}))

        # VDCD pack completion events (một phần nhà)
        if rng.random() < _clamp(0.55 + 0.25 * photo_ok, 0.1, 0.95):
            t_pack = t_disc + timedelta(hours=6 + rng.random() * 36)
            events.append(_mk_event(ctx, event_code="EVT_DISC_VDCD_PACK_CREATED", event_ts_utc=t_pack, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                    payload={"vdcd_pack_version": "DEMO_V1", "house_id": hid}))
            if rng.random() < _clamp(0.40 + 0.30 * photo_ok, 0.05, 0.95):
                t_api = t_pack + timedelta(hours=2 + rng.random() * 24)
                events.append(_mk_event(ctx, event_code="EVT_DISC_VDCD_API_PUBLISHED", event_ts_utc=t_api, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                        payload={"api_status": "PUBLISHED", "house_id": hid}))

        # 2) LEAD created
        if rng.random() < p_lead_given_covered:
            t_lead = t_disc + timedelta(hours=4 + rng.random() * 72)
            lead_id = f"LEAD_{i+1:05d}"
            events.append(_mk_event(ctx, event_code="EVT_ENG_LEAD_CREATED", event_ts_utc=t_lead, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                    payload={"lead_id": lead_id, "channel": "UST", "house_id": hid}))

            # 3) QUALIFIED
            if rng.random() < p_qual_given_lead:
                t_qual = t_lead + timedelta(hours=6 + rng.random() * 48)
                events.append(_mk_event(ctx, event_code="EVT_VER_HOUSE_QUALIFIED", event_ts_utc=t_qual, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                        payload={"qualify_score": round(0.7 + rng.random() * 0.25, 3), "house_id": hid}))

                # Evidence pack submitted/validated (phục vụ KPI evidence_pass_rate)
                if rng.random() < photo_ok:
                    t_evi = t_qual + timedelta(hours=1 + rng.random() * 24)
                    events.append(_mk_event(ctx, event_code="EVT_VER_EVIDENCE_PACK_SUBMITTED", event_ts_utc=t_evi, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                            payload={"evidence_count": int(3 + rng.random() * 5), "house_id": hid}))
                    # validate pass depends on field_err
                    if rng.random() < (1 - field_err):
                        t_val = t_evi + timedelta(hours=2 + rng.random() * 24)
                        events.append(_mk_event(ctx, event_code="EVT_VER_EVIDENCE_PACK_VALIDATED", event_ts_utc=t_val, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                                payload={"result": "PASS", "house_id": hid}))

                # 4) CLAIMED (Consent verified)
                claimed = rng.random() < p_claim_given_qual
                if claimed:
                    t_claim = t_qual + timedelta(hours=4 + rng.random() * (36 + 36 * (1 - photo_ok)))
                    events.append(_mk_event(ctx, event_code="EVT_VER_CONSENT_OTP_VERIFIED", event_ts_utc=t_claim, source_batch_id="SCENARIO_EVENTS", house_id=hid,
                                            payload={"consent_method": "OTP", "house_id": hid}))

                    # 5) TRANSACTION flow for some claimed houses
                    if rng.random() < p_fin_given_claim:
                        # create job_id per house
                        job_id = f"JOB_{hid[-4:]}"
                        # survey start delay influenced by stockout and capacity
                        base_h = 18.0
                        delay_factor = 1.0 + 1.6 * material_stockout + 0.9 * max(0.0, 0.12 - capacity_buffer)
                        lead_to_survey_h = base_h * delay_factor * (0.75 + 0.7 * rng.random())
                        t_survey_start = t_lead + timedelta(hours=lead_to_survey_h)
                        events.append(_mk_event(ctx, event_code="EVT_TRX_SITE_SURVEY_STARTED", event_ts_utc=t_survey_start, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"survey_team": "EPC_ADG", "house_id": hid, "job_id": job_id}))
                        t_survey_done = t_survey_start + timedelta(hours=1.5 + rng.random() * 6)
                        events.append(_mk_event(ctx, event_code="EVT_TRX_SITE_SURVEY_COMPLETED", event_ts_utc=t_survey_done, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"survey_result": "OK", "house_id": hid, "job_id": job_id}))

                        # quote created
                        t_quote = t_survey_done + timedelta(hours=3 + rng.random() * (18 + 24 * material_stockout))
                        events.append(_mk_event(ctx, event_code="EVT_TRX_CPQ_QUOTE_CREATED", event_ts_utc=t_quote, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"quote_version": "Q1", "house_id": hid, "job_id": job_id}))

                        # order signed with order value
                        roof_area = float(h.get("roof_area_m2") or 90)
                        order_value = max(0.0, roof_area * price_per_m2_vnd * (0.85 + 0.3 * rng.random()))
                        t_order = t_quote + timedelta(hours=6 + rng.random() * 48)
                        events.append(_mk_event(ctx, event_code="EVT_TRX_ORDER_SIGNED", event_ts_utc=t_order, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"order_value_vnd": round(order_value), "finance_mode": ("FINANCING" if rng.random() < financing_take else "CASH"),
                                                         "house_id": hid, "job_id": job_id}))

                        # cash deposit collected (if any)
                        deposit = order_value * deposit_rate
                        if deposit > 0:
                            t_deposit = t_order + timedelta(hours=2 + rng.random() * 24)
                            events.append(_mk_event(ctx, event_code="EVT_FIN_CASH_COLLECTED", event_ts_utc=t_deposit, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                    payload={"cash_type": "DEPOSIT", "cash_in_vnd": round(deposit), "house_id": hid, "job_id": job_id}))

                        # job started
                        t_job_start = t_order + timedelta(days=1 + rng.random() * 3)
                        events.append(_mk_event(ctx, event_code="EVT_TRX_JOB_STARTED", event_ts_utc=t_job_start, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"crew": "ADG_PRO", "house_id": hid, "job_id": job_id}))

                        # handover signed
                        job_days = 7.0 * (0.9 + 0.5 * rng.random()) * (1.0 + 1.1 * material_stockout) * (1.0 - 0.35 * capacity_buffer)
                        t_handover = t_job_start + timedelta(days=job_days)
                        events.append(_mk_event(ctx, event_code="EVT_TRX_HANDOVER_SIGNED", event_ts_utc=t_handover, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"handover": "SIGNED", "house_id": hid, "job_id": job_id}))

                        # rework opened (some jobs)
                        if rng.random() < rework_rate:
                            t_rework = t_handover + timedelta(hours=2 + rng.random() * 48)
                            events.append(_mk_event(ctx, event_code="EVT_OPS_REWORK_OPENED", event_ts_utc=t_rework, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                    payload={"rework_reason": "LEAK/ALIGN", "house_id": hid, "job_id": job_id}))

                        # final cash collected after DSO days from handover
                        final_amount = max(0.0, order_value - deposit)
                        t_final = t_handover + timedelta(days=dso_days * (0.7 + 0.6 * rng.random()))
                        events.append(_mk_event(ctx, event_code="EVT_FIN_CASH_COLLECTED", event_ts_utc=t_final, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"cash_type": "FINAL", "cash_in_vnd": round(final_amount), "house_id": hid, "job_id": job_id}))

                        # 6) GOLDEN (vàng hoá hồ sơ) — chọn một phần nhà đã FINANCIAL theo TARGET_GOLDEN_PER_MONTH
                        if target_golden_total > 0 and golden_done < target_golden_total:
                            # ưu tiên vàng hoá những nhà đã hoàn tất thu tiền cuối (FINAL)
                            if rng.random() < 0.65:
                                t_golden = t_final + timedelta(days=3 + rng.random() * 14)
                                events.append(_mk_event(
                                    ctx,
                                    event_code="EVT_VER_HOUSE_GOLDEN",
                                    event_ts_utc=t_golden,
                                    source_batch_id="SCENARIO_EVENTS",
                                    house_id=hid,
                                    payload={
                                        "golden_batch_id": f"GOLDEN_{ctx.run_id}",
                                        "golden_checklist_version": "GOLDEN_CHECK_V1",
                                        "golden_reason": "DEMO: vàng hoá theo mục tiêu/tháng",
                                        "house_id": hid,
                                    },
                                ))
                                golden_done += 1

                        # payout sent after latency
                        t_payout = t_final + timedelta(days=payout_latency_days * (0.8 + 0.6 * rng.random()))
                        events.append(_mk_event(ctx, event_code="EVT_FIN_PAYOUT_SENT", event_ts_utc=t_payout, source_batch_id="SCENARIO_EVENTS", house_id=hid, job_id=job_id,
                                                payload={"payout_vnd": round(order_value * float(params.get("INCENTIVE_RATE", 0.07) or 0.07)),
                                                         "cash_type": "FINAL", "house_id": hid, "job_id": job_id}))

        # inject some "bad" events for demo quarantine (data error)
        if rng.random() < field_err * 0.15:
            t_bad = t_disc + timedelta(hours=1 + rng.random() * 10)
            events.append(_mk_event(ctx, event_code="EVT_ENG_LEAD_CREATED", event_ts_utc=t_bad, source_batch_id="SCENARIO_EVENTS",
                                    house_id=None, payload={"lead_id": "BAD_NO_HOUSE"}))

    # Inject duplicates (same idempotency_key) for quarantine demo
    if events and dup_rate > 0:
        k = max(1, int(len(events) * dup_rate))
        picks = [events[int(rng.random() * len(events))] for _ in range(k)]
        for e in picks:
            dupe = dict(e)
            dupe["event_log_id"] = _uuid()
            # Keep same idempotency_key to force duplicate
            dupe["source_batch_id"] = "SCENARIO_EVENTS_DUP"
            events.append(dupe)

    meta["events_generated"] = len(events)
    return events, meta
