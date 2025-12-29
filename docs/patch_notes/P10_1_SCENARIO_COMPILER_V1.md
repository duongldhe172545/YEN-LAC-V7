# P10.1 — Scenario Compiler V1 + Param Studio What-if (DEMO)

## Mục tiêu
- Kéo slider (tham số) → **sinh dữ liệu DEMO** (event_log + finance_ledger) → KPI đổi thật.
- Giữ trục **House_ID state machine** và cơ chế **Gate/Quarantine/Kill-switch**.
- Append-only + hashchain: mỗi lần RUN tạo thư mục mới `demo_out/scenario_runs/<run_id>/`.

## 3 mảnh xương sống đã bổ sung
1) **Param → Event Generator** (`code/core/generators/event_generator_v1.py`)
- Sinh các event tối thiểu đủ cho KPI READY_DEMO (lead, qualified, consent claimed, survey, quote, order, job, handover, cash, payout…).
- Có tiêm **duplicate / missing-key** theo tham số để test Quarantine.

2) **Param → Ledger Generator** (`code/core/generators/ledger_generator_v1.py`)
- Tạo `finance_ledger.csv` từ event tài chính (cash collected/payout).
- Schema đơn giản, đủ đọc và đối soát DEMO.

3) **Constraint & Sanity Rules** (`code/core/constraints_v1.py`)
- Quarantine duplicate theo `idempotency_key`.
- Quarantine event thiếu `house_id`, thiếu `event_ts`, event_code sai.
- Sinh `consent_risk.jsonl` dựa trên **Pending Consent Aging** và ngưỡng `MAX_PENDING_CONSENT_HOURS`.

## Scenario Compiler
`code/core/scenario_compiler_v1.py`
- Copy skeleton store (registry + master) → overwrite event_log/ledger/house_master.
- Ghi hashchain cho event_log.
- Ghi `scenario_report.json` + append log vào `audit/kill_switch_log.jsonl`.

## UI Param Studio
`code/ok_computer/pages/05_PARAM_STUDIO.py`
- Bổ sung nút **RUN**: sinh store mới và tự chuyển data source sang **SCENARIO_RUN**.
- Hiển thị tóm tắt tiếng Việt: số nhà, số event, quarantine, pending consent, kill-switch.
- Tất cả đều gắn nhãn **DEMO / not real**.

## Lưu ý
- Các công thức sinh (tỷ lệ/chậm trễ/giá trị đơn hàng DEMO) chỉ để chạy mô phỏng, không được dùng làm claim sản xuất.
