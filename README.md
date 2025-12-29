# D2Com Pilot Yên Lạc — P10 Clean Demo Repo (SSOT V5.0.2)

Repo này là **bản demo gọn** để đọc đúng logic + chạy Streamlit.

## Chạy demo
```bash
pip install -r requirements.txt
python code/scripts/validate_registry.py --repo_root .
python code/scripts/build_demo_store.py --clean
pytest -q
streamlit run code/ok_computer/app.py
```

## Nguồn chuẩn (SSOT)
- `registry/` = sổ chuẩn (metrics/formulas/glossary/thresholds/events)
- `demo_inputs/` = dữ liệu giả lập để KPI ra số
- `audit/` = log append-only (gate/quarantine/kill-switch)

## Tài liệu nên đọc
- `START_HERE.md`
- `docs/P10_BLUEPRINT.md`
- `DEMO_RUN.md`
- `docs/war_room_playbook.md`
- `CHANGELOG_P10.md`

> Lưu ý: đây là demo pipeline + governance. Không dùng làm số liệu kinh doanh thật.

## File toàn vẹn (Integrity)
- `MANIFEST_FILES.txt`: danh sách file thuộc bundle.
- `MANIFEST_SHA256.txt` / `SHA256SUMS.txt`: mã băm SHA-256 để đối soát toàn vẹn.

## Communication layer (tài liệu diễn giải)
- `docs/communication_layer/`: tài liệu giải thích cho người không chuyên (không thay SSOT/registry).
