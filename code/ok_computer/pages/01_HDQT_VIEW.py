"""P10 CLEAN - HDQT View

Màn HĐQT: tối giản, đúng logic SSOT.

English → Việt (chuẩn hoá thuật ngữ):
- Board view: màn HĐQT (tổng quan)
- Pack: gói KPI (danh sách KPI chuẩn)
- Traffic light: đèn giao thông (xanh/vàng/đỏ)
"""

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd
import streamlit as st
import yaml

from registry_loader import load_registries, repo_root_from_here
from core.formula_engine import eval_metrics
from state import ensure_params_loaded, ensure_data_source
from utils.threshold_eval import evaluate_metric
from utils.glossary_utils import term_tooltip
from utils.ui_tables_vi import metric_lookup, vi_metric_label

example_map: Dict[str, str] = {
    "verified_house_id_count": "Số House_ID đã được xác minh trong ngày",
    "shadow_house_id_coverage": "Tỷ lệ House_ID chưa chính thức nhưng có dữ liệu hoạt động",
    "stuck_rate_critical": "Tỷ lệ hồ sơ kẹt ở trạng thái critical",

    "pending_consent_aging_hours": "Số giờ trung bình chờ consent",
    "consent_rate": "Tỷ lệ khách hàng đã đồng ý consent",
    "unconsented_pii_risk": "Rủi ro PII chưa consent",

    "lead_created_count": "Số lead được tạo mới",
    "lead_valid_rate": "Tỷ lệ lead hợp lệ",
    "cr_qualified_to_survey_rate": "Tỷ lệ Qualified → Survey",
}

st.set_page_config(page_title="HDQT View", layout="wide", initial_sidebar_state="expanded")

repo_root = repo_root_from_here()
regs = load_registries(repo_root)
ensure_params_loaded(repo_root)
ensure_data_source(repo_root)

metrics_df: pd.DataFrame = regs["metrics"]
formulas_df: pd.DataFrame = regs["formulas"]

st.title("🏛️ HĐQT View (P10 Clean) — đọc 1 phút")
st.caption("Nguồn KPI: Formula Engine + demo_inputs (giả lập). Append-only (chỉ thêm) log.")

pack_path = Path(repo_root) / "registry" / "kpi_packs" / "P10_BOARD_PACK_22.yaml"
if not pack_path.exists():
    st.error(f"Thiếu KPI pack: {pack_path}")
    st.stop()

pack = yaml.safe_load(pack_path.read_text(encoding="utf-8")) or {}
pack_codes: List[str] = [str(x) for x in (pack.get("metrics") or [])]

ready = set(formulas_df.loc[formulas_df["status"] == "READY_DEMO", "metric_code"].astype(str).tolist())
selected = [c for c in pack_codes if c in ready]
missing = [c for c in pack_codes if c not in ready]

with st.sidebar:
    st.subheader("Board KPI pack")
    st.write(pack.get("meta", {}))
    st.caption(f"READY_DEMO in pack: {len(selected)}/{len(pack_codes)}")
    if missing:
        st.warning("Một số KPI trong pack chưa READY_DEMO: " + ", ".join(missing))
    show_details = st.checkbox("Hiện drilldown (công thức/ngưỡng)", value=False)

params = st.session_state.get("param_values") or {}
ctx = {"params": params, "param_alias": st.session_state.get("param_alias") or {}}

results = eval_metrics(repo_root, metric_codes=set(selected), ctx=ctx)


def _metric_row(code: str) -> pd.Series | None:
    m = metrics_df[metrics_df["metric_code"] == code]
    return m.iloc[0] if not m.empty else None


def _fmt(v: Any, unit: str) -> str:
    if v is None:
        return "N/A"
    try:
        fv = float(v)
    except Exception:
        return str(v)

    if unit == "vnd":
        return f"{fv:,.0f} đ"
    if unit == "rate":
        # Rate chuẩn là [0,1]. Nếu vượt: cảnh báo data drift (lệch dữ liệu).
        if fv < 0 or fv > 1:
            return f"{fv:.2%} ⚠︎"
        return f"{fv:.2%}"
    if unit == "hours":
        return f"{fv:.1f} h"
    if unit == "count":
        return f"{fv:,.0f}"
    return f"{fv:.2f}"


def _emoji(color: str) -> str:
    return {"GREEN": "🟢", "AMBER": "🟠", "RED": "🔴"}.get(color, "⚪")


def render_group(title: str, codes: List[str]) -> None:
    st.subheader(title)
    cols = st.columns(3)
    for i, code in enumerate(codes):
        col = cols[i % 3]
        with col:
            mr = _metric_row(code)
            unit = str(mr["unit"]) if mr is not None else ""
            name_vi = str(mr["metric_name_vi"]) if mr is not None else code
            val = results.get(code).value if code in results else None
            color, tier = evaluate_metric(repo_root, code, val, params=params)

            st.markdown(f"**{_emoji(color)} {name_vi}**")
            st.metric(label=name_vi, value=_fmt(val, unit))
            st.caption(mr['definition_vi'] if mr is not None else '')
            st.caption(f"Mã KPI: {code}")
            st.caption(f"Ngưỡng (Tier): {tier} | {term_tooltip(code, fallback='')}" )

            if show_details:
                with st.expander("Drilldown", expanded=False):
                    fr = formulas_df[formulas_df["metric_code"] == code]
                    if not fr.empty:
                        st.code(fr.iloc[0]["expression_dsl"], language="json")
                    else:
                        st.info("Không tìm thấy công thức trong formulas.csv")

                    # threshold rule preview
                    th = regs.get("thresholds") or {}
                    spec = None
                    for t in (th.get("thresholds") or []):
                        if t.get("metric_code") == code:
                            spec = t
                            break
                    if spec:
                        st.json(spec)
                    else:
                        st.info("Chưa có ngưỡng (threshold) cho KPI này.")


# Grouping aligned with pack order
render_group("🧱 Data spine (House_ID)", [
    "verified_house_id_count",
    "shadow_house_id_coverage",
    "stuck_rate_critical",
])

render_group("🛡️ Consent/PII risk (Quản trị & an toàn)", [
    "pending_consent_aging_hours",
    "consent_rate",
    "unconsented_pii_risk",
])

render_group("🎯 Lead & conversion (Lead & chuyển đổi)", [
    "lead_created_count",
    "lead_valid_rate",
    "cr_qualified_to_survey_rate",
    "sla_lead_to_survey_hours",
    "sla_survey_to_quote_hours",
])

render_group("🧰 Ops quality (Chất lượng vận hành)", [
    "first_time_right_rate",
    "rework_rate",
    "ops_sla_ontime_rate",
    "evidence_pass_rate",
    "survey_pack_completion_rate",
    "vdcd_pack_completion_rate",
])

render_group("💸 Cash & incentive (Tiền & chi trả)", [
    "cash_in_today_vnd",
    "avg_order_value_vnd",
    "fin_dso_days",
    "prepaid_rate",
    "vam_payout_latency_hours",
])

st.divider()

st.info(
    "Nếu thấy KPI có dấu ⚠︎ (rate >100% hoặc <0%): đó là **data drift** (lệch dữ liệu) trong demo_inputs hoặc window không khớp. "
    "Hãy kiểm tra Gate/Quarantine và công thức trong Registry."
)


st.divider()
st.subheader("### Bảng KPI (dễ đọc) – có giải nghĩa")
rows = []
for code in selected:
    mr = _metric_row(code)
    unit = str(mr["unit"]) if mr is not None else ""
    val = results.get(code).value if code in results else None
    color, tier = evaluate_metric(repo_root, code, val, params=params)
    rows.append({
        "KPI": vi_metric_label(metrics_df, code),
        "Giá trị": _fmt(val, unit),
        "Đơn vị": unit,
        "Màu": color,
        "Ngưỡng (Tier)": tier,
        "Giải nghĩa": str(mr["definition_vi"]) if mr is not None else "",
        "Ví dụ": example_map.get(code, ""),
        "Mã kỹ thuật": code,
    })
df_kpi = pd.DataFrame(rows)
st.dataframe(df_kpi, use_container_width=True)
