# haiphat-agent — Agent xưởng bạt Hải Phát

Agent tự xử lý: tính giá, tư vấn, khối lượng, lên đơn Google Sheet. **Gặp câu khó thì dừng lại hỏi người thật, không bịa.**

## Kiến trúc (dự kiến)

- **LangGraph** điều phối; LLM tự chạy local qua **Ollama** (không gọi API trả phí).
- **Tool = code của `haiphat_core`** (tính tiền, chia bộ, khối lượng, gửi sheet) → số tiền luôn đúng, LLM không tự tính.
- **Human-in-the-loop**: câu ngoài phạm vi / không chắc / trước khi ghi sheet → `interrupt`, chờ người duyệt rồi chạy tiếp.

## Cài đặt

```bash
ln -s ../haiphat-core/haiphat_core haiphat_core     # lõi nghiệp vụ dùng chung (chỉ có trên máy, đã gitignore)
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

Đổi giá / quy tắc: sửa trong `../haiphat-core/haiphat_core/` — chatbot và agent cùng dùng bản mới.
