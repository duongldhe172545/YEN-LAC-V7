# P10 CLEAN BLUEPRINT (MÔ HÌNH SẠCH)

> P10-LOCK (2025-12-28): bản khóa chuẩn integrity (MANIFEST + SHA256) và dọn sạch artefacts.

Tài liệu này mô tả **bản chốt mô hình sạch P10** để chạy demo mà không bị rối bởi quá nhiều patch/file trùng.

## 1) Mục tiêu P10
- **1 repo = 1 SSOT**: chỉ giữ đúng các thứ cần để chạy demo và đọc logic.
- **UI tối giản**: người đọc không lạc đường, không bị “dashboard ví dụ” đánh lừa.
- **Registry-first**: mọi khái niệm/KPI/threshold/event đều đi qua `registry/`.

> Lưu ý: Demo Inputs (dữ liệu giả lập) chỉ để chứng minh **đường ống (pipeline)** và **kỷ luật (governance)**, không phải số liệu thật.

## 2) Bất biến hệ thống (System Invariants)
1) **House_ID state machine (Máy trạng thái House_ID)**
   - 5 trạng thái: `SHADOW → QUALIFIED → CLAIMED → FINANCIAL → GOLDEN`.
   - Trạng thái phải suy ra từ **event log** (nhật ký sự kiện), không sửa tay.

2) **Append-only (Chỉ thêm)**
   - Event log, gate log, quarantine log, kill-switch log: **cấm sửa lịch sử**.

3) **Consent-first (Đồng thuận trước)**
   - Chưa có consent (đồng ý) thì **không được lưu PII** (Personally Identifiable Information = dữ liệu định danh cá nhân).
   - Chạm ngưỡng consent-risk (rủi ro đồng thuận) thì phải siết hoặc dừng (kill-switch).

4) **No evidence, no pay (Không bằng chứng không trả tiền)**
   - Payout (chi trả) chỉ xảy ra khi event đạt chuẩn + evidence (bằng chứng) đầy đủ.

## 3) Cấu trúc thư mục P10 (gọn, ít định dạng)

```
D2Com_Pilot_YenLac_P10_CLEAN/
  START_HERE.md
  DEMO_RUN.md
  README.md
  requirements.txt

  registry/                      # SSOT: KPI/event/threshold/glossary
  demo_inputs/                   # Dữ liệu giả lập để KPI ra số
  audit/                         # Append-only logs (gate/quarantine/killswitch)

  code/ok_computer/              # Streamlit app + core engine
  code/scripts/                  # build_demo_store, validate_registry, ...

  docs/                          # Playbook & blueprint cho người
  tests/                         # smoke + unit tests
```

**Định dạng chủ đạo:** `*.md`, `*.csv`, `*.yaml`, `*.py`, `*.xlsx` (chỉ giữ 2–3 file Excel cần thiết cho demo).

## 4) Canonical sources (Nguồn chuẩn)
- `registry/metrics.csv`: định nghĩa KPI (KPI definition).
- `registry/formulas.csv`: công thức KPI (Formula) theo DSL.
- `registry/glossary.csv`: từ điển Anh–Việt (bắt buộc).
- `registry/thresholds.yaml`: ngưỡng traffic-light + kill-switch.
- `registry/events.yaml`: chuẩn event + schema.
- `demo_inputs/*`: dữ liệu giả lập, có thể thay bằng ingest thật sau.

## 5) UI tối giản (5 màn)
1) **Start Here**: đọc 1 phút, biết bấm đâu.
2) **HDQT View**: Board Pack (gói KPI lõi) theo nhóm Data→Lead→Ops→Cash→Risk.
3) **HouseID StateMachine**: đếm house theo trạng thái + tín hiệu tắc.
4) **Gate/Quarantine/Kill-switch**: màn vận hành, soi lỗi và ngưỡng.
5) **Glossary/Registry**: tra nghĩa & xem định nghĩa KPI/event/threshold.

## 6) Dọn sạch đã làm gì trong P10
- **Bỏ**: thư mục bundle chồng chéo (`03_Registry/` vs `02_Repo_Complete/`), chỉ giữ **1 repo**.
- **Bỏ**: dashboard “ví dụ minh hoạ” gây nhiễu.
- **Bỏ**: các page dev nhiều nhưng không phục vụ mục tiêu demo.
- **Bỏ**: docx/pdf/png dư thừa trong repo demo (giảm định dạng).
- **Gộp**: Gate + Quarantine + Kill-switch thành 1 page.
- **Gộp**: Glossary + Registry Viewer thành 1 page.

## 7) Checklist chất lượng tối thiểu (P10 Definition of Done)
- `python code/scripts/validate_registry.py --repo_root .` phải PASS.
- `pytest -q` phải chạy xanh (ít nhất smoke test).
- Streamlit chạy và 5 page load không lỗi.
- Glossary load được từ `registry/glossary.csv` (không còn “provisional 8 terms”).

## 8) Việc để dành (không nhét vào P10 để tránh rối)
- **Simulation Engine (Máy mô phỏng)**: scenario → sinh event/cash → KPI.
- **Ingest thật** từ UAV/CRM/SAP: cần hợp đồng API + schema + data retention.
- **Role-based access control** (phân quyền): HĐQT/UST/ADG Pro/HSC.

