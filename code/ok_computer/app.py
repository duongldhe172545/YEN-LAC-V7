"""P10 CLEAN - Streamlit entrypoint

Trang Home nên cực gọn: giải thích app là gì + hướng người đọc sang Start Here.
"""

from pathlib import Path

import streamlit as st

from registry_loader import load_registries

st.set_page_config(page_title="D2Com Pilot Yên Lạc (P10 Clean)", page_icon="🧠", layout="wide")

# CSS nhẹ để UI gọn (không ảnh hưởng logic).
st.markdown(
    """
<style>
  .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
  div[data-testid="stMetric"] { border: 1px solid rgba(15, 23, 42, 0.08); padding: 0.8rem; border-radius: 14px; }
  div[data-testid="stMarkdownContainer"] p { line-height: 1.45; }
</style>
""",
    unsafe_allow_html=True,
)

st.title("🧠 D2Com Pilot Yên Lạc | P10 Clean Demo")
st.caption("Registry-first, demo_inputs giả lập, append-only log. Nếu mày mới vào: mở trang **Start Here** ở sidebar.")

regs = load_registries()
repo_root = Path(regs.get("repo_root") or ".")

col1, col2 = st.columns(2)

with col1:
    st.subheader("📦 Registry Snapshot (SSOT)")
    try:
        thresholds_meta = (regs.get("thresholds") or {}).get("meta", {})
    except Exception:
        thresholds_meta = {}

    metrics = regs.get("metrics")
    formulas = regs.get("formulas")
    glossary = regs.get("glossary")
    
    st.write({
        "repo_root": str(repo_root),
        "metrics_rows": 0 if metrics is None else len(metrics),
        "formulas_rows": 0 if formulas is None else len(formulas),
        "glossary_rows": 0 if glossary is None else len(glossary),
        "thresholds.version": thresholds_meta.get("version"),
        "thresholds.patch_id": thresholds_meta.get("patch_id"),
        "effective_date": thresholds_meta.get("effective_date"),
    })

with col2:
    st.subheader("▶️ Cách chạy local")
    st.code(
        """pip install -r requirements.txt
streamlit run code/ok_computer/app.py
"""
    )
    st.markdown(
        """
**Gợi ý đọc nhanh:**
- Start Here → hiểu app trong 1 phút.
- HDQT View → đọc KPI.
- Gate/Quarantine/Kill-switch → soi khi KPI đỏ.
- Glossary/Registry → tra nghĩa + xem định nghĩa.
"""
    )

st.info("Demo này cố tình tối giản UI để không đánh lạc hướng khỏi House_ID state machine + Gate/Kill-switch.")
