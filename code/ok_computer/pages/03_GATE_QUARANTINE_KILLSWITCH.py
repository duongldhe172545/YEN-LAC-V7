"""P10 CLEAN - Gate + Quarantine + Kill-switch

Trang kỹ thuật dành cho người vận hành.

English → Việt:
- Gate: cổng kiểm (cổng chặn sai chuẩn)
- Quarantine: cách ly (đưa sang hàng chờ xử lý)
- Kill-switch: cầu dao ngắt (ngưỡng rủi ro)
"""

import time
from pathlib import Path

import pandas as pd
import streamlit as st

from audit_store import append_jsonl, read_jsonl
from registry_loader import load_registries
from utils.ui_tables_vi import rename_audit_columns_vi, build_event_name_map, vi_event_label, format_gate_matrix_table

from utils.glossary_utils import term_label, term_tooltip


st.set_page_config(page_title="Gate/Quarantine/Kill-switch", layout="wide")
st.title("🧯 Gate + Quarantine + Kill-switch")
st.caption("Một trang để soi nguyên nhân khi KPI đỏ: cổng kiểm, hàng bị chặn, và log cầu dao.")

regs = load_registries()
repo_root = Path(regs["repo_root"])

tab1, tab2, tab3 = st.tabs(["🚦 Gate (Cổng kiểm)", "🧊 Quarantine (Cách ly)", "🧨 Kill-switch (Cầu dao)"])

# --------------------
# Tab 1: Gate
# --------------------
with tab1:
    gate = regs.get("gate_matrix") or {}
    meta = (gate.get("meta") or {})
    st.caption(f"gate_matrix version: {meta.get('version')} | build_date: {meta.get('build_date')}")
    st.subheader("Gate Matrix (Không bằng chứng – Không trả)")
    st.json(gate.get("gates", gate))
    st.divider()
    st.subheader("Gate Matrix dạng bảng (đọc như tiếng Việt)")
    ev_map = build_event_name_map(regs["events"]) if regs.get("events") is not None else {}
    tables = format_gate_matrix_table(gate, event_map=ev_map, metrics_df=regs.get("metrics"))
    for gate_code, df_gate in tables.items():
        st.markdown(f"**{gate_code}**")
        st.dataframe(df_gate, use_container_width=True)
    st.info("Gate runtime thật sẽ đọc gate_matrix + evidence log. Demo chỉ hiển thị SSOT.")

# --------------------
# Tab 2: Quarantine
# --------------------
with tab2:
    log_path = repo_root / "audit" / "quarantine_queue.jsonl"
    st.caption(f"Log: {log_path}")

    records = read_jsonl(log_path)
    if records:
        df = pd.DataFrame(records)
        df = rename_audit_columns_vi(df)

        # Việt hoá tên KPI nếu log có metric_code
        if "metric_code" in df.columns:
            df["Tên KPI (VI)"] = df["metric_code"].apply(lambda c: term_label(str(c)) or str(c))
            df["Giải nghĩa KPI"] = df["metric_code"].apply(lambda c: term_tooltip(str(c)) or "")

        # Bóc tách thông tin quan trọng từ 'Bản ghi gốc' để người thường nhìn cũng hiểu
        if "Bản ghi gốc" in df.columns:
            def _pick(d, k):
                try:
                    return (d or {}).get(k)
                except Exception:
                    return None
            df["Mã sự kiện"] = df["Bản ghi gốc"].apply(lambda x: _pick(x, "event_code") if isinstance(x, dict) else None)
            df["Tên sự kiện (VI)"] = df["Mã sự kiện"].apply(lambda c: vi_event_label(str(c), event_map=build_event_name_map(regs.get("events"))) if c else "")
            df["House_ID"] = df["Bản ghi gốc"].apply(lambda x: _pick(x, "house_id") if isinstance(x, dict) else None)

        show = df.sort_values(by=df.columns[0], ascending=False)
        st.dataframe(show, use_container_width=True)
    else:
        st.info("Chưa có record.")

    st.divider()
    st.subheader("Thêm record quarantine (append-only)")
    with st.form("add_q"):
        scope = st.selectbox("Phạm vi (Scope)", ["house", "lead", "job", "transaction", "system"])
        entity_id = st.text_input("entity_id (house_id/lead_id/job_id/txn_id)")
        reason = st.text_area("reason")
        evidence_ref = st.text_input("evidence_ref (event_id / file / uri)")
        severity = st.selectbox("severity", ["LOW", "MEDIUM", "HIGH", "CRITICAL"])
        submitted = st.form_submit_button("Append")

    if submitted:
        rec = {
            "ts_epoch": int(time.time()),
            "scope": scope,
            "entity_id": entity_id,
            "severity": severity,
            "reason": reason,
            "evidence_ref": evidence_ref,
            "status": "OPEN",
        }
        append_jsonl(log_path, rec)
        st.success("Đã append.")
        st.rerun()

# --------------------
# Tab 3: Kill-switch
# --------------------
with tab3:
    thresholds = regs.get("thresholds") or {}
    metrics: pd.DataFrame = regs.get("metrics")
    log_path = repo_root / "audit" / "kill_switch_log.jsonl"

    st.markdown("### 🔥 Nhóm rủi ro Consent/PII (phải đọc kỹ)")
    st.info(
        "- "
        f"{term_label('unconsented_pii_risk')}: {term_tooltip('unconsented_pii_risk')}\n"
        f"- {term_label('pending_consent_aging_hours', fallback='Pending consent aging (giờ)')}: Giờ treo chờ consent; quá ngưỡng phải xin lại hoặc xóa PII."
    )

    # pick kill-switch metrics from metrics.csv (kill_switch == True)
    if metrics is not None and not metrics.empty and "kill_switch" in metrics.columns:
        ks_df = metrics[metrics["kill_switch"].astype(str).str.lower().isin(["true", "1", "yes"])]["metric_code"].astype(str).tolist()
    else:
        ks_df = []

    st.caption(f"Log: {log_path} | kill-switch metrics: {len(ks_df)}")

    metric_code = st.selectbox(
        "Chọn metric_code",
        options=ks_df if ks_df else (metrics["metric_code"].astype(str).tolist() if metrics is not None else []),
    )
    st.caption(term_tooltip(metric_code))
    value = st.number_input("Giá trị (giả lập)", value=0.0)

    action_tier = st.selectbox("Mức phản ứng (action_tier)", [1, 2, 3], index=2)
    notes = st.text_area("Ghi chú")

    col1, col2 = st.columns(2)
    with col1:
        if st.button("TRIGGER (log only)", type="primary"):
            rec = {
                "ts_epoch": int(time.time()),
                "metric_code": metric_code,
                "value": value,
                "action_tier": action_tier,
                "notes": notes,
                "mode": "SIMULATION",
            }
            append_jsonl(log_path, rec)
            st.success("Đã ghi kill-switch log (simulation).")

    with col2:
        st.write("Xem ngưỡng (Threshold preview)")
        rules = [r for r in (thresholds.get("thresholds", []) or []) if r.get("metric_code") == metric_code]
        st.json(rules[0] if rules else {})

    st.divider()
    st.subheader("Nhật ký kill-switch gần đây")
    records = read_jsonl(log_path)
    if records:
        df = pd.DataFrame(records)
        df = rename_audit_columns_vi(df)

        # Việt hoá tên KPI nếu log có metric_code
        if "metric_code" in df.columns:
            df["Tên KPI (VI)"] = df["metric_code"].apply(lambda c: term_label(str(c)) or str(c))
            df["Giải nghĩa KPI"] = df["metric_code"].apply(lambda c: term_tooltip(str(c)) or "")

        # Bóc tách thông tin quan trọng từ 'Bản ghi gốc' để người thường nhìn cũng hiểu
        if "Bản ghi gốc" in df.columns:
            def _pick(d, k):
                try:
                    return (d or {}).get(k)
                except Exception:
                    return None
            df["Mã sự kiện"] = df["Bản ghi gốc"].apply(lambda x: _pick(x, "event_code") if isinstance(x, dict) else None)
            df["Tên sự kiện (VI)"] = df["Mã sự kiện"].apply(lambda c: vi_event_label(str(c), event_map=build_event_name_map(regs.get("events"))) if c else "")
            df["House_ID"] = df["Bản ghi gốc"].apply(lambda x: _pick(x, "house_id") if isinstance(x, dict) else None)

        show = df.sort_values(by=df.columns[0], ascending=False)
        st.dataframe(show, use_container_width=True)
    else:
        st.info("Chưa có log.")
