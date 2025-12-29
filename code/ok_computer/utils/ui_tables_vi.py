"""ui_tables_vi.py

Helpers to render *Vietnamese-friendly* tables in Streamlit without changing SSOT logic.

Nguyên tắc:
- SSOT vẫn là registry (metrics/formulas/glossary/events/thresholds...) và dữ liệu store.
- Lớp UI chỉ *hiển thị* thân thiện (việt hoá cột, thêm giải nghĩa, ví dụ).
- Không đổi code/field trong dữ liệu đầu vào.

English → Việt:
- decorate: bọc thêm lớp hiển thị (không động vào lõi)
- label: nhãn hiển thị
- explanation: giải nghĩa (đọc 1 phút hiểu)
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import pandas as pd


def _safe_str(x: Any) -> str:
    if x is None:
        return ""
    try:
        if pd.isna(x):
            return ""
    except Exception:
        pass
    return str(x)


def build_event_name_map(events_yaml: Dict[str, Any]) -> Dict[str, str]:
    """event_code -> name_vi"""
    m: Dict[str, str] = {}
    for e in (events_yaml.get("events") or []):
        code = _safe_str(e.get("event_code")).strip()
        if not code:
            continue
        name = _safe_str(e.get("name_vi")).strip()
        if name:
            m[code] = name
    return m


def metric_lookup(metrics_df: pd.DataFrame, metric_code: str) -> Dict[str, str]:
    if metrics_df is None or metrics_df.empty:
        return {}
    m = metrics_df[metrics_df["metric_code"].astype(str) == str(metric_code)]
    if m.empty:
        return {}
    r = m.iloc[0]
    return {
        "metric_code": _safe_str(r.get("metric_code")),
        "name_vi": _safe_str(r.get("metric_name_vi")),
        "definition_vi": _safe_str(r.get("definition_vi")),
        "unit": _safe_str(r.get("unit")),
        "k_level": _safe_str(r.get("k_level")),
        "kill_switch": _safe_str(r.get("kill_switch")),
    }


def term_lookup(glossary_df: pd.DataFrame, term_code: str) -> Dict[str, str]:
    if glossary_df is None or glossary_df.empty:
        return {}
    g = glossary_df[glossary_df["term_code"].astype(str) == str(term_code)]
    if g.empty:
        return {}
    r = g.iloc[0]
    return {
        "term_code": _safe_str(r.get("term_code")),
        "vi": _safe_str(r.get("vi")),
        "en": _safe_str(r.get("en")),
        "definition_vi": _safe_str(r.get("definition_vi")),
        "example": _safe_str(r.get("example")),
        "source": _safe_str(r.get("source")),
    }


def vi_metric_label(metrics_df: pd.DataFrame, code: str) -> str:
    info = metric_lookup(metrics_df, code)
    name = info.get("name_vi") or code
    return f"{name} ({code})" if code and name else code


def vi_event_label(event_map: Dict[str, str], code: str) -> str:
    name = (event_map or {}).get(code) or ""
    return f"{name} ({code})" if name else code


def format_metrics_registry_table(df: pd.DataFrame) -> pd.DataFrame:
    """metrics.csv -> bảng dễ đọc"""
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    # chọn cột quan trọng, tránh ngợp
    cols = [
        "metric_code",
        "metric_name_vi",
        "definition_vi",
        "unit",
        "k_level",
        "kill_switch",
        "window",
        "thresholds_ref",
        "notes",
    ]
    cols = [c for c in cols if c in out.columns]
    out = out[cols]
    out = out.rename(
        columns={
            "metric_code": "Mã KPI",
            "metric_name_vi": "Tên KPI (tiếng Việt)",
            "definition_vi": "Giải nghĩa (đọc 1 câu hiểu)",
            "unit": "Đơn vị",
            "k_level": "Tầng K",
            "kill_switch": "Cầu dao ngắt",
            "window": "Cửa sổ đo",
            "thresholds_ref": "Tham chiếu ngưỡng",
            "notes": "Ghi chú",
        }
    )
    return out


def format_formulas_registry_table(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    cols = [
        "formula_id",
        "metric_code",
        "metric_name_vi",
        "expression_vi",
        "expression_dsl",
        "inputs_required",
        "status",
        "notes",
    ]
    cols = [c for c in cols if c in out.columns]
    out = out[cols]
    out = out.rename(
        columns={
            "formula_id": "Mã công thức",
            "metric_code": "Mã KPI",
            "metric_name_vi": "Tên KPI (tiếng Việt)",
            "expression_vi": "Công thức (tiếng Việt)",
            "expression_dsl": "Công thức (DSL/máy)",
            "inputs_required": "Dữ liệu cần có",
            "status": "Trạng thái",
            "notes": "Ghi chú",
        }
    )
    return out


def format_glossary_table(df: pd.DataFrame) -> pd.DataFrame:
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    cols = ["term_code", "vi", "en", "definition_vi", "example", "source"]
    cols = [c for c in cols if c in out.columns]
    out = out[cols]
    out = out.rename(
        columns={
            "term_code": "Mã thuật ngữ",
            "vi": "Thuật ngữ (tiếng Việt)",
            "en": "English",
            "definition_vi": "Giải nghĩa",
            "example": "Ví dụ",
            "source": "Nguồn",
        }
    )
    return out


def format_events_table(events_yaml: Dict[str, Any]) -> pd.DataFrame:
    evs = events_yaml.get("events") or []
    if not evs:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    for e in evs:
        rows.append(
            {
                "Mã sự kiện": _safe_str(e.get("event_code")),
                "Tên sự kiện (tiếng Việt)": _safe_str(e.get("name_vi")),
                "Nhóm": _safe_str(e.get("category")),
                "Phạm vi": _safe_str(e.get("entity_scope")),
                "Vai trò tạo": ", ".join([_safe_str(x) for x in (e.get("actor_roles") or []) if _safe_str(x)]),
                "Trạng thái tác động": _safe_str(e.get("state_impact")),
                "Bằng chứng cần": ", ".join([_safe_str(x) for x in (e.get("evidence_required") or []) if _safe_str(x)]),
                "Payload bắt buộc": _safe_str(e.get("payload_required")),
            }
        )
    return pd.DataFrame(rows)


def format_thresholds_table(thresholds_yaml: Dict[str, Any], metrics_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
    ths = thresholds_yaml.get("thresholds") or []
    if not ths:
        return pd.DataFrame()
    rows: List[Dict[str, Any]] = []
    for t in ths:
        mcode = _safe_str(t.get("metric_code"))
        name_vi = ""
        if metrics_df is not None and not metrics_df.empty:
            info = metric_lookup(metrics_df, mcode)
            name_vi = info.get("name_vi") or ""
        rows.append(
            {
                "KPI": f"{name_vi} ({mcode})" if name_vi else mcode,
                "Tầng K": _safe_str(t.get("k_level")),
                "Đơn vị": _safe_str(t.get("unit")),
                "Hướng": _safe_str(t.get("direction")),
                "Cầu dao ngắt": bool(t.get("kill_switch")),
                "Ngưỡng/Tier": _safe_str(t.get("tiers")),
                "Ghi chú (giải nghĩa)": _safe_str(t.get("notes")),
                "Evidence": _safe_str(t.get("evidence_ref")),
            }
        )
    return pd.DataFrame(rows)


def format_gate_matrix_table(gate_yaml: Dict[str, Any], event_map: Optional[Dict[str, str]] = None, metrics_df: Optional[pd.DataFrame] = None) -> Dict[str, pd.DataFrame]:
    """Return dict gate_name -> table"""
    gates = gate_yaml.get("gates") or {}
    out: Dict[str, pd.DataFrame] = {}
    for gate_code, items in gates.items():
        rows = []
        for it in (items or []):
            metrics = it.get("metrics") or []
            events = it.get("events") or []
            metrics_str = ", ".join(
                [vi_metric_label(metrics_df, str(m)) if metrics_df is not None else str(m) for m in metrics]
            )
            events_str = ", ".join([vi_event_label(event_map or {}, str(e)) for e in events])
            rows.append(
                {
                    "Hạng mục kiểm": _safe_str(it.get("item")),
                    "KPI liên quan": metrics_str,
                    "Sự kiện liên quan": events_str,
                    "Hành động khi lỗi": _safe_str(it.get("action")),
                }
            )
        out[str(gate_code)] = pd.DataFrame(rows)
    return out


def rename_audit_columns_vi(df: pd.DataFrame) -> pd.DataFrame:
    """Đổi tên cột audit sang tiếng Việt + thêm cột 'Diễn giải' nếu có đủ dữ liệu.

    Lưu ý: 'Diễn giải' chỉ là cách ghép lại từ chính các trường có sẵn (không bịa thêm).
    """
    if df is None or df.empty:
        return pd.DataFrame()
    out = df.copy()
    rename = {
        "ingest_ts": "Thời điểm (ingest)",
        "source_batch_id": "Batch nguồn",
        "reason": "Lý do cách ly",
        "errors": "Lỗi",
        "record": "Bản ghi gốc",
        "accepted": "Nhận",
        "duplicated": "Trùng",
        "quarantined": "Cách ly",
    }
    out = out.rename(columns={k: v for k, v in rename.items() if k in out.columns})

    # Add explain column (purely derived)
    explain_parts = []
    if "Lý do cách ly" in out.columns:
        explain_parts.append(out["Lý do cách ly"].astype(str))
    if "Lỗi" in out.columns:
        explain_parts.append(out["Lỗi"].astype(str))
    if explain_parts:
        out["Diễn giải"] = explain_parts[0]
        for s in explain_parts[1:]:
            out["Diễn giải"] = out["Diễn giải"].astype(str) + " | " + s.astype(str)

    return out
