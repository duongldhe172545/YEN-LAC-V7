from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from core.constraints_v1 import apply_event_constraints


def _iso(dt: datetime) -> str:
    return dt.astimezone(timezone(timedelta(hours=7))).isoformat()


def _event(*, code: str, ts: datetime, idem: str, house_id: str = "H1", payload: dict | None = None):
    return {
        "event_log_id": f"LOG_{idem}",
        "ingest_ts": datetime.now(timezone.utc).isoformat(),
        "source_batch_id": "TEST",
        "event_code": code,
        "event_ts": _iso(ts),
        "idempotency_key": idem,
        "house_id": house_id,
        "payload": payload or {"house_id": house_id},
    }


def test_quarantine_golden_before_financial():
    repo_root = Path(__file__).resolve().parents[1]
    now = datetime.now(timezone.utc)
    events = [
        _event(
            code="EVT_VER_HOUSE_GOLDEN",
            ts=now,
            idem="IDEM_GOLDEN_1",
            payload={
                "house_id": "H1",
                "golden_batch_id": "B1",
                "golden_checklist_version": "V1",
            },
        )
    ]
    ok, q, stats = apply_event_constraints(events, repo_root=repo_root)
    assert len(ok) == 0
    assert any(x.reason_code == "STATE_MACHINE_ORDERING" for x in q)
    assert stats["ordering_quarantined"] >= 1


def test_quarantine_financial_before_claimed():
    repo_root = Path(__file__).resolve().parents[1]
    now = datetime.now(timezone.utc)
    events = [
        _event(
            code="EVT_FIN_CASH_COLLECTED",
            ts=now,
            idem="IDEM_CASH_1",
            payload={"house_id": "H1", "cash_type": "DEPOSIT", "cash_in_vnd": 1_000_000},
        )
    ]
    ok, q, _ = apply_event_constraints(events, repo_root=repo_root)
    assert len(ok) == 0
    assert any(x.reason_code == "STATE_MACHINE_ORDERING" for x in q)


def test_allow_multiple_cash_events_after_claimed():
    repo_root = Path(__file__).resolve().parents[1]
    now = datetime.now(timezone.utc)
    events = [
        _event(code="EVT_VER_HOUSE_QUALIFIED", ts=now, idem="IDEM_Q"),
        _event(code="EVT_VER_CONSENT_OTP_VERIFIED", ts=now + timedelta(hours=1), idem="IDEM_C"),
        _event(
            code="EVT_FIN_CASH_COLLECTED",
            ts=now + timedelta(hours=2),
            idem="IDEM_DEP",
            payload={"house_id": "H1", "cash_type": "DEPOSIT", "cash_in_vnd": 1_000_000},
        ),
        _event(
            code="EVT_FIN_CASH_COLLECTED",
            ts=now + timedelta(hours=3),
            idem="IDEM_FIN",
            payload={"house_id": "H1", "cash_type": "FINAL", "cash_in_vnd": 2_000_000},
        ),
        _event(
            code="EVT_VER_HOUSE_GOLDEN",
            ts=now + timedelta(hours=4),
            idem="IDEM_G",
            payload={"house_id": "H1", "golden_batch_id": "B1", "golden_checklist_version": "V1"},
        ),
    ]
    ok, q, stats = apply_event_constraints(events, repo_root=repo_root)
    assert stats["ordering_quarantined"] == 0
    assert len(q) == 0
    assert len(ok) == len(events)


def test_quarantine_duplicate_idempotency_key():
    repo_root = Path(__file__).resolve().parents[1]
    now = datetime.now(timezone.utc)
    events = [
        _event(code="EVT_VER_HOUSE_QUALIFIED", ts=now, idem="IDEM_DUP"),
        _event(code="EVT_VER_HOUSE_QUALIFIED", ts=now + timedelta(minutes=1), idem="IDEM_DUP"),
    ]
    ok, q, stats = apply_event_constraints(events, repo_root=repo_root)
    assert len(ok) == 1
    assert any(x.reason_code == "DUPLICATE_IDEMPOTENCY" for x in q)
    assert stats["duplicate_quarantined"] == 1
