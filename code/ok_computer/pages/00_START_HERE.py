"""P10 CLEAN - Start Here

Trang mở đầu cho demo D2Com Pilot Yên Lạc.

Nguyên tắc (bám SSOT):
- Data-first (Dữ liệu là trước): KPI lõi là House_ID state machine.
- Append-only (Chỉ thêm): log chỉ được thêm, cấm sửa lịch sử.
- Gate (Cổng kiểm): Không bằng chứng thì không được ghi nhận & không chi.
- Kill-switch (Cầu dao ngắt): Chạm ngưỡng rủi ro thì cảnh báo/siết/dừng theo tier.

Lưu ý: App đang chạy dữ liệu GIẢ LẬP (demo_inputs). Không dùng như số liệu thật.
"""

from pathlib import Path

import streamlit as st

from registry_loader import repo_root_from_here

st.set_page_config(page_title="Start Here", layout="wide")

st.title("🧭 Start Here | D2Com Pilot Yên Lạc (P10 Clean Demo)")
st.caption("1 phút hiểu app, 3 phút biết bấm đâu khi số xấu. Demo data, không phải số liệu thật.")

repo_root = repo_root_from_here()

with st.expander("🧱 Cái gì là SSOT (Single Source of Truth = Nguồn chuẩn duy nhất)?", expanded=False):
    st.markdown(
        """
- `registry/` là SSOT cho **định nghĩa**: KPI (chỉ số), công thức, ngưỡng, event (sự kiện).
- `demo_inputs/` là **dữ liệu giả lập** để KPI ra số.
- `audit/` là log append-only cho quarantine (cách ly) và kill-switch (cầu dao).

Nếu thiếu/đứt ở đâu: ưu tiên kiểm tra `registry/` trước.
"""
    )
    st.write({
        "repo_root": str(repo_root),
        "registry": str(Path(repo_root) / "registry"),
        "demo_inputs": str(Path(repo_root) / "demo_inputs"),
        "audit": str(Path(repo_root) / "audit"),
    })

st.markdown("## 🧠 Luồng đọc nhanh theo vai")

col1, col2 = st.columns(2)

with col1:
    st.markdown(
        """
### 🏛️ HĐQT (Board)
1. Vào **HDQT View**: nhìn 5 trạng thái House_ID + 3 rủi ro đỏ.
2. Nếu thấy **RED (Đỏ)**: chuyển ngay sang **Gate + Quarantine + Kill-switch** để soi nguyên nhân.
3. Nếu số vẫn mơ hồ: mở **Glossary + Registry** để tra nghĩa và xem KPI lấy từ đâu.
"""
    )

with col2:
    st.markdown(
        """
### 🧰 Thực địa (UST / Field Runner / ADG Pro)
1. Vào **Gate + Quarantine + Kill-switch**: xử hàng bị chặn trước.
2. Vào **House_ID State Machine**: xem tắc ở đoạn nào (thường tắc consent).
3. Quay về **HDQT View**: xem số đã cải thiện chưa.
"""
    )

st.markdown("## 🗺️ Bản đồ trang (P10 Clean)")

st.markdown(
    """
- **HDQT View**: 1 phút nhìn là hiểu (K0–K8 rút gọn cho demo).
- **House_ID State Machine**: trực quan hóa SHADOW→QUALIFIED→CLAIMED→FINANCIAL→GOLDEN.
- **Gate + Quarantine + Kill-switch**: cổng kiểm, hàng bị cách ly, log cầu dao.
- **Glossary + Registry**: tra Anh-Việt + xem định nghĩa trong registry.
"""
)

st.markdown("## ✅ Checklist khi app ‘ra số lạ’")

st.markdown(
    """
1. KPI có công thức không? (Registry: formulas.csv)
2. KPI có dữ liệu nguồn demo chưa? (demo_inputs/events + finance_ledger)
3. Có bị thiếu consent/PII không? (Kill-switch: unconsented_pii_risk, pending_consent_aging_hours)
4. Tỷ lệ >100%? Thường là do mẫu demo đang “nhồi” số, hoặc window không khớp.
"""
)
