"""P10 CLEAN - Param Studio (Vietnamese-friendly)

Mục tiêu:
- Hiển thị bảng tham số (Param Master) theo ngôn ngữ tự nhiên.
- Kéo slider để ghi đè giá trị tham số trong session_state (phục vụ Formula/Threshold).
- Không bịa số: chỉ đọc từ Param Master + giá trị người dùng kéo.

English → Việt:
- Param Studio: xưởng tham số (chỗ thử các giả định)
- knob/slider: nút gạt
- override: ghi đè tạm thời (trong phiên)
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from registry_loader import load_registries
from state import ensure_params_loaded


st.set_page_config(page_title="Param Studio", layout="wide")

st.title("🎛️ Param Studio (Xưởng tham số)")
st.caption(
    "Bảng này dùng để *đọc hiểu* tham số theo tiếng Việt và thử chỉnh giá trị. "
    "Hiện tại tham số sẽ được lưu trong phiên (session) để phục vụ Formula/Threshold; "
    "và có thể *chạy kịch bản* để tự sinh event/ledger (DEMO) theo tham số."
)

regs = load_registries()
repo_root = Path(regs["repo_root"])

ensure_params_loaded(repo_root)

defs = st.session_state.get("param_defs") or []
values = st.session_state.get("param_values") or {}

if not defs:
    st.warning("Không tìm thấy Param Master trong demo_inputs/params/ (thiếu dữ liệu tham số).")
    st.stop()

# Build display table
rows = []
for d in defs:
    rows.append(
        {
            "Nhóm": d.group,
            "Mã tham số": d.code,
            "Tên (VI + EN)": d.name_vi_en,
            "Đơn vị": d.unit,
            "Default": d.default,
            "Min": d.min_value,
            "Max": d.max_value,
            "Step": d.step,
            "Tác động (K-level / State)": d.impact,
            "Ví dụ dễ hiểu": d.example,
            "Evidence/Note": d.evidence_note,
            "Giá trị hiện tại": values.get(d.code, d.default),
        }
    )

df = pd.DataFrame(rows)


# =========================
# 🚀 Scenario Compiler (kéo slider → dữ liệu đổi → KPI đổi)
# =========================
st.subheader("🚀 Chạy kịch bản What-if (DEMO)")
st.caption(
    "Khi bấm **RUN**, hệ thống sẽ:\n"
    "1) Sinh *event_log* (nhật ký sự kiện) từ tham số,\n"
    "2) Sinh *finance_ledger* (sổ tiền) từ event,\n"
    "3) Áp dụng *Constraint & Quarantine* (ràng buộc + cách ly: lọc sự kiện phi lý),\n"
    "4) Ghi log *append-only* (chỉ thêm, không sửa) + *hashchain* (chuỗi băm chống sửa) để kiểm toán.\n\n"
    "⚠️ Nhãn bắt buộc: **DEMO / not real** (dữ liệu giả lập để thử KPI, không phải số sản xuất)."
)

colA, colB, colC = st.columns([2, 2, 3])
with colA:
    cap_houses = st.number_input(
        "Giới hạn số nhà mô phỏng (để app không nặng)",
        min_value=50,
        max_value=5000,
        value=1000,
        step=50,
        help="TOTAL_HOUSES_IN_SCOPE trong Param Master có thể lớn. Ở demo ta cap để chạy nhanh.",
    )
with colB:
    run_label = st.text_input(
        "Nhãn kịch bản (để dễ nhớ)",
        value="DEMO_SCENARIO",
        help="Ví dụ: 'Tăng độ phủ data', 'Tăng DSO', 'Giảm stockout'...",
    )
with colC:
    st.write("**Mẹo đọc nhanh:**")
    st.write("- Quarantine > 0: có sự kiện lỗi/ghi trùng, đã bị cách ly.")
    st.write("- Kill-switch = TRIP: rủi ro consent/PII vượt ngưỡng, mô hình nên dừng.")

run_btn = st.button("▶️ RUN (Sinh dữ liệu + Tính KPI)", type="primary")

if run_btn:
    from core.scenario_compiler_v1 import compile_scenario_v1

    # compile scenario into store snapshot
    res = compile_scenario_v1(repo_root, values, run_label=run_label, cap_houses=int(cap_houses))

    st.session_state["data_source_mode"] = "SCENARIO_RUN"
    st.session_state["scenario_run_id"] = res.run_id

    # Switch store root immediately for this session
    import os
    os.environ["D2COM_STORE_ROOT"] = str(res.store_root)

    st.success(f"Đã sinh kịch bản: {res.run_id}")
    st.json(res.report, expanded=False)

    # Hiển thị bảng tóm tắt dễ đọc (VI)
    rep = res.report
    k = rep.get("kill_switch") or {}
    cstats = rep.get("constraint_stats") or {}
    meta = rep.get("gen_meta") or {}
    st.markdown("### 📌 Tóm tắt (đọc 30 giây)")
    st.write(f"- Số nhà mô phỏng: **{rep.get('house_count_generated')}**")
    st.write(f"- Số sự kiện sinh ra: **{meta.get('events_generated')}**")
    st.write(f"- Hợp lệ (được tính KPI): **{cstats.get('events_ok')}**")
    st.write(f"- Bị cách ly (quarantine): **{cstats.get('events_quarantined')}** (trùng/thiếu khóa/phi lý)")
    st.write(f"- Pending consent quá giờ: **{rep.get('pending_consent_over_threshold_count')}**")
    st.write(f"- Kill-switch (consent/PII): **{'TRIP' if k.get('is_tripped') else 'OK'}**  "
             f"(value={k.get('value')} / threshold={k.get('threshold')})")

    # Show warnings
    ws = rep.get("param_warnings") or []
    if ws:
        st.warning("Có tham số nằm ngoài vùng hợp lý, đã ép về vùng an toàn để demo chạy:")
        st.dataframe(pd.DataFrame(ws), use_container_width=True)

    # Quick preview: quarantine reasons
    qpath = Path(rep.get("store_root")) / "data" / "quarantine" / "quarantine_events.jsonl"
    if qpath.exists():
        import json
        rows = []
        with qpath.open("r", encoding="utf-8") as f:
            for i, line in enumerate(f):
                if i >= 200:
                    break
                if line.strip():
                    rows.append(json.loads(line))
        if rows:
            st.markdown("### 🧊 Quarantine (Cách ly sự kiện lỗi) — xem mẫu")
            view = pd.DataFrame([{"Lý do": r.get("reason_vi"), "Mã": r.get("reason_code"), "event_code": (r.get("event") or {}).get("event_code"),
                                 "house_id": (r.get("event") or {}).get("house_id")} for r in rows])
            st.dataframe(view, use_container_width=True)

    st.info("Nguồn dữ liệu đã tự chuyển sang **SCENARIO_RUN**. Qua các tab khác sẽ thấy KPI đổi theo kịch bản.")
    st.divider()

tab_knobs, tab_table = st.tabs(["🎚️ Nút gạt nhanh", "📋 Bảng tham số đầy đủ"])

with tab_knobs:
    st.subheader("15–25 nút gạt hay dùng (để người thường thử nhanh)")
    st.caption("Danh sách này lấy theo nhóm phổ biến trong Param Master. Muốn đầy đủ thì xem tab Bảng tham số.")
    q = st.text_input("Tìm nhanh theo mã/tên", placeholder="VD: DSO, LEAD, RATE, CONSENT...")
    view = df.copy()
    if q:
        mask = (
            view["Mã tham số"].astype(str).str.contains(q, case=False, na=False)
            | view["Tên (VI + EN)"].astype(str).str.contains(q, case=False, na=False)
            | view["Nhóm"].astype(str).str.contains(q, case=False, na=False)
        )
        view = view[mask]

    # Choose up to 25 by default (first rows after filtering)
    view = view.head(25)

    for _, r in view.iterrows():
        code = r["Mã tham số"]
        name = r["Tên (VI + EN)"]
        unit = r["Đơn vị"]
        default = r["Default"]
        vmin = r["Min"]
        vmax = r["Max"]
        step = r["Step"] if pd.notna(r["Step"]) else None

        st.markdown(f"**{name}**  \n*Mã:* `{code}` | *Đơn vị:* {unit or '—'}")
        st.caption(f"Ví dụ dễ hiểu: {r.get('Ví dụ dễ hiểu') or '—'}")
        note = r.get("Evidence/Note") or ""
        if note:
            st.caption(f"Ghi chú/Evidence: {note}")

        # Slider for numeric params only
        cur = values.get(code, default)
        if pd.notna(vmin) and pd.notna(vmax) and pd.notna(default):
            # safe casting
            try:
                cur_f = float(cur) if cur is not None else float(default)
                vmin_f = float(vmin)
                vmax_f = float(vmax)
                step_f = float(step) if step is not None and pd.notna(step) and float(step) > 0 else None
            except Exception:
                st.info("Tham số này không phải dạng số chuẩn để kéo slider. Xem tab Bảng tham số.")
                st.divider()
                continue

            new_val = st.slider(
                label="Giá trị",
                min_value=vmin_f,
                max_value=vmax_f,
                value=max(min(cur_f, vmax_f), vmin_f),
                step=step_f if step_f is not None else (vmax_f - vmin_f) / 100.0,
                key=f"slider_{code}",
            )
            # write back
            values[code] = new_val
        else:
            st.info("Tham số này không có Min/Max rõ để kéo slider (hoặc là dạng phân loại). Xem tab Bảng tham số.")
        st.divider()

    st.session_state["param_values"] = values
    st.success("Đã lưu giá trị tham số trong phiên. Qua trang HĐQT/KPI để xem tác động (nếu công thức/ngưỡng có dùng tham số).")

with tab_table:
    st.subheader("Bảng tham số (đủ cột, có giải nghĩa + ví dụ)")
    st.caption("Đây là bảng đọc hiểu, không phải bảng 'bịa số'. Mọi nội dung lấy từ Param Master.")
    st.dataframe(df, use_container_width=True)