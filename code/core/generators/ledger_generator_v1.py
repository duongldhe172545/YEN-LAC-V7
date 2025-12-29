
"""
ledger_generator_v1.py — Param → Ledger Generator (Bộ sinh sổ tiền từ tham số) V1.

Mục tiêu:
- Tạo finance_ledger.csv (sổ thu/chi) từ event_log DEMO.
- Không thay logic KPI: KPI đọc event_log/ledger như registry chỉ ra.
- Append-only: mỗi scenario run tạo 1 ledger mới (không sửa ledger cũ).

English → Việt:
- ledger: sổ tiền (ghi thu/chi)
- cash in: tiền vào
- payout: chi trả
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple
import pandas as pd


def build_finance_ledger_v1(events: List[Dict[str, Any]], params: Dict[str, Any]) -> pd.DataFrame:
    """Sinh ledger tối giản từ các event tài chính.

    Quy ước:
    - EVT_FIN_CASH_COLLECTED → CASH_IN (DEPOSIT/FINAL)
    - EVT_FIN_PAYOUT_SENT → CASH_OUT (PAYOUT)
    """
    rows: List[Dict[str, Any]] = []
    for e in events:
        code = str(e.get("event_code") or "")
        payload = e.get("payload") or {}
        job_id = e.get("job_id")
        house_id = e.get("house_id")
        ts = e.get("event_ts")
        if code == "EVT_FIN_CASH_COLLECTED":
            cash_type = str(payload.get("cash_type") or "UNKNOWN")
            amt = float(payload.get("cash_in_vnd") or 0.0)
            rows.append({
                "ledger_id": str(e.get("event_id") or e.get("idempotency_key") or ""),
                "event_code": code,
                "event_ts": ts,
                "house_id": house_id,
                "job_id": job_id,
                "direction": "IN",
                "txn_type": f"CASH_IN_{cash_type}",
                "amount_vnd": round(amt, 2),
                "note": "DEMO ledger from event_log",
                "source_batch_id": str(e.get("source_batch_id") or ""),
            })
        elif code == "EVT_FIN_PAYOUT_SENT":
            amt = float(payload.get("payout_vnd") or 0.0)
            rows.append({
                "ledger_id": str(e.get("event_id") or e.get("idempotency_key") or ""),
                "event_code": code,
                "event_ts": ts,
                "house_id": house_id,
                "job_id": job_id,
                "direction": "OUT",
                "txn_type": "PAYOUT",
                "amount_vnd": round(amt, 2),
                "note": "DEMO payout",
                "source_batch_id": str(e.get("source_batch_id") or ""),
            })

    df = pd.DataFrame(rows)
    if df.empty:
        # keep schema stable
        df = pd.DataFrame(columns=["ledger_id","event_code","event_ts","house_id","job_id","direction","txn_type","amount_vnd","note","source_batch_id"])
    return df
