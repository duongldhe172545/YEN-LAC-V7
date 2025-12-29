# START HERE (BẮT ĐẦU TỪ ĐÂY) — P10 CLEAN

Mục tiêu: chạy demo nhanh, đọc đúng logic, không lạc vào “màn ví dụ”.

## 1) 5 bước chạy demo

### Bước 1: cài thư viện
```bash
pip install -r requirements.txt
```

### Bước 2: kiểm tra registry (SSOT)
```bash
python code/scripts/validate_registry.py --repo_root .
```

### Bước 3: build demo store (tạo kho dữ liệu demo)
```bash
python code/scripts/build_demo_store.py --clean
```

### Bước 4: smoke test / unit test
```bash
pytest -q
```

### Bước 5: chạy Streamlit
```bash
streamlit run code/ok_computer/app.py
```

## 2) “Quy luật mô hình” tối thiểu

1) **House_ID state machine (Máy trạng thái House_ID)**: `SHADOW → QUALIFIED → CLAIMED → FINANCIAL → GOLDEN`.

2) **Append-only (Chỉ thêm)**: event/gate/quarantine/kill-switch log chỉ *thêm*, cấm sửa lịch sử.

3) **Consent-first (Đồng thuận trước)**: chưa có consent thì không lưu **PII** (Personally Identifiable Information = dữ liệu định danh cá nhân).

4) **Kill-switch (Cầu dao ngắt)**: chạm ngưỡng rủi ro (đặc biệt consent-risk) thì cảnh báo/siết/dừng.

5) **No evidence, no pay (Không bằng chứng không trả tiền)**: payout chỉ theo event + evidence.

## 3) 5 màn chính trong UI (để không lạc)

- **00 Start Here**: đọc 1 phút, biết bấm đâu.
- **01 HDQT View**: HĐQT đọc KPI theo Board Pack.
- **02 HouseID StateMachine**: xem House_ID theo trạng thái + tín hiệu tắc.
- **03 Gate/Quarantine/Kill-switch**: màn vận hành, soi lỗi và ngưỡng.
- **04 Glossary/Registry**: tra nghĩa thuật ngữ, xem định nghĩa KPI/event.

## 4) File nên đọc khi cần hiểu sâu

- `docs/P10_BLUEPRINT.md` (mô hình sạch P10, vì sao bỏ bớt file)
- `DEMO_RUN.md` (kịch bản chạy demo)
- `docs/war_room_playbook.md` (playbook vận hành war-room)
- `registry/` (metrics/formulas/glossary/thresholds/runbook_actions)

## Integrity (Đối soát toàn vẹn file)
- `MANIFEST_FILES.txt`: danh sách file thuộc bundle (không gồm các file manifest/checksum).
- `MANIFEST_SHA256.txt` và `SHA256SUMS.txt`: checksum SHA-256 cho toàn bộ file trong manifest.
- Cách kiểm: `sha256sum -c SHA256SUMS.txt` (Linux/Mac) hoặc dùng tool tương đương trên Windows.

## Docs lớp diễn giải (Communication Layer)
- `docs/communication_layer/`: tài liệu giải thích (ví dụ “Simplified Causal Model”). Lưu ý: **không thay thế SSOT**.
