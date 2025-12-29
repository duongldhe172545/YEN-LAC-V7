# demo_out

Thư mục output sinh ra khi chạy demo (build store, snapshot KPI, logs).

- Trong bản **P10-LOCK**, thư mục này **không chứa dữ liệu store** để tránh trùng lặp (drift) với `registry/` và `demo_inputs/`.
- Khi cần build store: dùng hướng dẫn trong `DEMO_RUN.md` hoặc chạy script build (nếu có) để sinh `demo_out/store/` tại máy của bạn.

