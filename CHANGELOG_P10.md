# CHANGELOG (P10 CLEAN CUT)

Mục tiêu file này: gom lịch sử patch quan trọng vào **1 nơi** để repo demo không bị “vá chồng vá”.

## P8 (2025-12-27) — Fix UTF-8 BOM cho Excel
- Thêm UTF-8 BOM cho `metrics.csv`, `formulas.csv`, `glossary.csv` để Excel đọc tiếng Việt không lỗi font.

## P9 (2025-12-28) — Demo ready
- Chuẩn hóa DEMO_RUN + nguồn dữ liệu demo.
- Chốt KPI Pack READY_DEMO và bổ sung demo events/finance ledger để KPI ra số.
- Thêm derived tables builder + smoke test + unit test tối thiểu.

## P9.1–P9.3 (2025-12-28) — UI + glossary + logic
- Cập nhật UI/Theme/Start Here.
- Vá đường dẫn registry + đảm bảo Glossary Anh–Việt hiển thị từ `registry/glossary.csv`.
- Sửa demo logic để tránh chỉ số “ảo” (ví dụ conversion >100%) bằng cách đánh dấu cảnh báo trong UI.

## P10 (2025-12-28) — CLEAN CUT
- **Cắt gọn cấu trúc**: chỉ giữ 1 repo demo tự chứa, bỏ các thư mục bundle chồng chéo.
- **Xóa trùng**: bỏ các file trùng tên/khác hoa-thường trong `docs/`.
- **UI tối giản**: giữ 5 page đúng mục tiêu (Start Here, HDQT View, HouseID StateMachine, Gate/Quarantine/Kill-switch, Glossary/Registry).
- **Fix lỗi registry_loader**: bổ sung load `glossary.csv` để UI không còn “provisional 8 terms”.

> Ghi chú: lịch sử patch chi tiết (từng note lẻ) đã được chủ động bỏ ra khỏi P10 để repo demo gọn và dễ vận hành.

## P10-LOCK (2025-12-28) — Khóa chuẩn Integrity
- Dọn sạch artefacts phát sinh: `.pytest_cache/`, `__pycache__/`, dữ liệu `demo_out/` (giữ `demo_out/README.md` làm placeholder).
- Thêm `MANIFEST_FILES.txt` + `MANIFEST_SHA256.txt` và regen `SHA256SUMS.txt` theo **đúng file thực có** trong bundle (tránh tham chiếu file không tồn tại).
- Bổ sung `docs/communication_layer/` chứa tài liệu “Simplified Causal Model” và README gắn nhãn: chỉ là lớp diễn giải, **không thay SSOT**.

## P10.1 (2025-12-28) — Việt hoá UI "đọc 1 phút hiểu" cho *mọi bảng*
- Thêm `utils/ui_tables_vi.py`: hàm bọc hiển thị bảng theo tiếng Việt (đổi tên cột + thêm giải nghĩa/ví dụ từ registry/Param Master).
- Vá trang **Glossary + Registry**: tìm kiếm đúng cột (`en/vi/definition_vi`), hiển thị bảng metrics/formulas/glossary/events/thresholds/gate_matrix dạng “dễ đọc”.
- Vá trang **Gate/Quarantine/Kill-switch**: bảng log đổi tên cột + thêm cột “Diễn giải” (ghép từ reason/errors, không bịa thêm).
- Vá trang **HĐQT View**: KPI card hiển thị tên/giải nghĩa tiếng Việt + bổ sung bảng KPI tổng hợp có cột “Giải nghĩa”.
- Thêm trang **Param Studio**: hiển thị Param Master có “Ví dụ dễ hiểu/Evidence” + slider lưu override trong session (chưa sinh event/ledger).


## P10.1b (2025-12-28) — Scenario Compiler V1 (What-if thật: Param → Event/Ledger + Constraints)
- Thêm `core/scenario_compiler_v1.py`: tạo run mới trong `demo_out/scenario_runs/<run_id>/store` (copy registry+master, overwrite event_log/ledger), ghi `scenario_report.json`, append log `audit/kill_switch_log.jsonl`.
- Thêm `core/generators/event_generator_v1.py`: bộ sinh event DEMO bám House_ID state machine, đủ event cho KPI READY_DEMO.
- Thêm `core/generators/ledger_generator_v1.py`: bộ sinh finance ledger từ event tài chính.
- Thêm `core/constraints_v1.py`: luật ràng buộc + quarantine (duplicate, thiếu house_id/event_ts…) và consent_risk dựa trên pending consent aging.
- Nâng cấp `Param Studio`: thêm nút **RUN** để sinh dữ liệu + tự chuyển data source sang **SCENARIO_RUN**; hiển thị tóm tắt tiếng Việt + kill-switch.
- Nâng cấp `state.py`: thêm chế độ **SCENARIO_RUN** để chọn run trong sidebar.

> Nhắc lại: dữ liệu sinh ra là **DEMO / not real**, không được dùng làm claim sản xuất.


## P10.1.1 – Fix GOLDEN + Việt hoá bảng (2025-12-28)
- Bổ sung event `EVT_VER_HOUSE_GOLDEN` và nối transition FINANCIAL→GOLDEN trong house_state_machine.
- Event Generator V1 sinh GOLDEN theo tham số `TARGET_GOLDEN_PER_MONTH` (scale theo cap_houses).
- Constraint V1 chặn GOLDEN khi thiếu payload hoặc chưa có FINANCIAL trước đó.
- UI: các bảng ở HĐQT / Gate / Glossary hiển thị thêm giải nghĩa + ví dụ theo ngôn ngữ tự nhiên.


## P10.1.2 – State ordering + KPI table + pytest log (2025-12-29)
- House_ID state machine: thêm self-transition `FINANCIAL→FINANCIAL` qua `EVT_FIN_CASH_COLLECTED` để hỗ trợ thu tiền nhiều đợt (DEPOSIT/FINAL) mà không bị hiểu nhầm là nhảy cóc.
- Constraints V1: enforce ordering theo `registry/house_state_machine.yaml` (chặn FINANCIAL trước CLAIMED, chặn GOLDEN trước FINANCIAL) và trả về `reason_vi` rõ ràng.
- Tests: bổ sung `tests/test_validity_rules.py` (ordering/idempotency, multi-cash).
- Patch artifacts: thêm `patch_artifacts/` chứa KPI table (baseline vs 2 scenario) và pytest log để kiểm toán nhanh.
