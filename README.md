# haiphat-agent — Agent bán hàng xưởng bạt Hải Phát

Agent kiểu **ReAct** (LangGraph): LLM đọc tin khách, tự quyết định gọi tool nào (ghi đơn, báo giá, chuyển người),
đọc kết quả rồi trả lời. **Mọi con số do code tính** (`haiphat_core`), LLM không tự tính.
Gặp câu khó → dừng (`interrupt`) chờ nhân viên. Model chạy local qua **Ollama**, không gọi API trả phí.

## Cấu trúc (theo template chính thức [langchain-ai/react-agent](https://github.com/langchain-ai/react-agent))

```
src/haiphat_agent/
  graph.py     graph: call_model ⇄ tools (biến `graph` — langgraph.json trỏ vào đây)
  state.py     State: messages (add_messages) + don (đơn hàng) + is_last_step
  context.py   Context: model, think, ollama_url… (truyền lúc invoke; mặc định lấy từ biến môi trường)
  tools.py     4 tool: ghi_tam · ghi_thong_tin · bao_gia · goi_nguoi
  don.py       ghi đơn / tóm tắt / báo giá — thuần Python, dùng haiphat_core
  prompts.py   prompt hệ thống
  utils.py     tạo chat model Ollama
  chat.py      chat thử trong terminal
  web/         giao diện web chat thử (FastAPI + 1 trang HTML)
tests/unit_tests/         không cần Ollama (model giả trả lời theo kịch bản)
tests/integration_tests/  chạy model thật (chậm)
langgraph.json · Makefile · .env.example
```

## Graph

```
START → call_model ─(có tool_calls)→ tools ─(chưa xong)→ call_model …
              └─(không)→ END              └─(nhân viên đã trả lời qua goi_nguoi)→ END
```

| Tool | Làm gì |
|---|---|
| `ghi_tam(ngang, cao, loai, so_luong)` | ghi 1 tấm vào đơn (state), kiểm tra số đo theo mét |
| `ghi_thong_tin(loai, ten, sdt, dia_chi, ghi_chu, chia_2_bo, so_bo_phu_kien)` | ghi các thông tin khác |
| `bao_gia()` | tính giá từ đơn; tấm ngang > 6m chưa chọn → báo 2 phương án (1 bộ / chia 2 bộ) |
| `goi_nguoi(ly_do, cau_nhap)` | `interrupt` → nhân viên trả lời → câu đó gửi khách |

Chốt chặn: tool lỗi `max_tool_errors` (3) lần trong 1 lượt, hoặc sắp chạm `recursion_limit` → tự chuyển người.

## Chạy

```bash
ln -s ../haiphat-core/haiphat_core haiphat_core   # lõi nghiệp vụ (chỉ có trên máy, đã gitignore)
uv venv && uv pip install -e ".[dev,ui]"
make test                  # unit test, không cần Ollama
make ui                    # giao diện web http://localhost:8100 (cần Ollama + qwen3)
make chat                  # hoặc chat trong terminal
```

## Trạng thái (bước 1)

Đã xong: graph, 4 tool, interrupt, chốt chặn lỗi, giao diện web, 15 unit test. Thử với **qwen3 1.7B** trên laptop:

| | Kết quả |
|---|---|
| Không bật thinking | không gọi tool nào, trả lời thẳng (sai) |
| Bật thinking (`THINK=1`) | gọi được tool; "cao 3 ngang 4 xám" → tự sửa sau 1 lỗi → báo **đúng 660.000 đồng**; nhưng hay gọi thừa tool, 40–170 s/tin |
| Tool có tham số lồng nhau (danh sách object) | model điền sai tên trường, lặp lỗi 8 lần → đã đổi sang tham số phẳng |

→ 1.7B gọi tool chưa ổn định. Bước tiếp: chấm trên bộ đề bằng qwen3 4B/8B (Kaggle), thêm tool `tra_tai_lieu` (RAG).
