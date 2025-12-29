"""P10 CLEAN - Glossary + Registry

Mục tiêu: Người đọc không bị ngợp thuật ngữ.
- Glossary (Từ điển): Anh–Việt, định nghĩa ngắn.
- Registry (Sổ cái chuẩn): metrics/formulas/thresholds/events...

English → Việt:
- Glossary: từ điển thuật ngữ
- Registry: sổ đăng ký chuẩn (SSOT)
"""

import pandas as pd
import streamlit as st

from registry_loader import load_registries

from utils.ui_tables_vi import (
    build_event_name_map,
    format_events_table,
    format_formulas_registry_table,
    format_gate_matrix_table,
    format_glossary_table,
    format_metrics_registry_table,
    format_thresholds_table,
)


st.set_page_config(page_title="Glossary + Registry", layout="wide")

st.title("📖 Glossary + Registry (Anh–Việt | SSOT)")
st.caption("Nếu thấy chỗ nào nhiều chữ Anh: tra Glossary trước, rồi xem registry để biết KPI lấy từ đâu.")

regs = load_registries()

tab_g, tab_r = st.tabs(["📘 Glossary (Từ điển)", "🗄️ Registry Viewer (Sổ cái)"])

with tab_g:
    gl = regs["glossary"]
    if gl is None or (hasattr(gl, "empty") and gl.empty):
        st.error("Không tìm thấy glossary.csv trong registry/ (thiếu SSOT).")
        st.stop()

    st.markdown("### 🔍 Tìm trong Glossary")
    q = st.text_input("Nhập từ khoá", placeholder="e.g., KPI, Evidence, DSO, House_ID...")
    d = gl.copy()
    if q:
        mask = (
            d["en"].astype(str).str.contains(q, case=False, na=False)
            | d["vi"].astype(str).str.contains(q, case=False, na=False)
            | d["definition_vi"].astype(str).str.contains(q, case=False, na=False)
        )
        d = d[mask]

    st.write(f"📚 Tổng: {len(gl):,} | Kết quả lọc: {len(d):,}")
    st.dataframe(format_glossary_table(d), use_container_width=True)

with tab_r:
    st.markdown("### Registry Viewer")
    choice = st.selectbox(
        "Chọn registry",
        [
            "metrics.csv",
            "formulas.csv",
            "events.yaml",
            "thresholds.yaml",
            "metric_alias.yaml",
            "gate_matrix.yaml",
            "causal_edges.yaml",
            "registry_lints.yaml",
            "runbook_actions.yaml",
        ],
    )

    if choice == "metrics.csv":
        df: pd.DataFrame = regs["metrics"]
        st.write(f"Rows: {len(df):,}")
        qq = st.text_input("Search metric_code")
        if qq:
            df = df[df["metric_code"].astype(str).str.contains(qq, case=False, na=False)]
        st.dataframe(format_metrics_registry_table(df), use_container_width=True)

    elif choice == "formulas.csv":
        df: pd.DataFrame = regs.get("formulas", pd.DataFrame())
        st.write(f"Rows: {len(df):,}")
        qq = st.text_input("Search formula_id / metric_code")
        if qq and not df.empty:
            mask = df["formula_id"].astype(str).str.contains(qq, case=False, na=False) | df["metric_code"].astype(str).str.contains(qq, case=False, na=False)
            df = df[mask]
        st.dataframe(format_formulas_registry_table(df), use_container_width=True)

    elif choice == "events.yaml":
        ev = regs["events"]
        st.json(ev.get("spec", {}))
        st.subheader("Danh sách sự kiện (dễ đọc)")
        st.dataframe(format_events_table(ev), use_container_width=True)

    elif choice == "thresholds.yaml":
        th = regs["thresholds"]
        st.json(th.get("meta", {}))
        st.subheader("Ngưỡng cảnh báo / cầu dao (dễ đọc)")
        st.dataframe(format_thresholds_table(th, metrics_df=regs.get("metrics")), use_container_width=True)

    elif choice == "gate_matrix.yaml":
        gm = regs["gate_matrix"]
        ev_map = build_event_name_map(regs["events"])
        tables = format_gate_matrix_table(gm, event_map=ev_map, metrics_df=regs.get("metrics"))
        for gate_code, df_gate in tables.items():
            st.subheader(f"Gate: {gate_code}")
            st.dataframe(df_gate, use_container_width=True)

    else:
        key = choice.replace(".yaml", "")
        mapping = {
            "metric_alias": "metric_alias",
            "gate_matrix": "gate_matrix",
            "causal_edges": "causal_edges",
            "registry_lints": "registry_lints",
            "runbook_actions": "runbook_actions",
        }
        st.json(regs[mapping[key]])