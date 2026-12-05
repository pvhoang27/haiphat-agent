"""Chat thử agent trong terminal: `make chat` (hoặc `.venv/bin/python -m haiphat_agent.chat`).

Gõ tin khách. Agent dừng (interrupt) khi gọi goi_nguoi → bạn đóng vai nhân viên gõ câu trả lời
(Enter trống = dùng câu nháp của agent). Lệnh: /don (xem đơn), /moi (khách mới), /thoat.
Cấu hình qua biến môi trường (xem .env.example): MODEL, THINK, OLLAMA_URL.
"""

from __future__ import annotations

import time
import uuid

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from . import don as D
from .context import Context
from .graph import builder


def in_cac_buoc(messages) -> None:
    """In các lần gọi tool và kết quả (để xem agent đã làm gì)."""
    for m in messages:
        if isinstance(m, AIMessage) and m.tool_calls:
            for tc in m.tool_calls:
                print(f"   🔧 {tc['name']}({tc['args']})")
        elif isinstance(m, ToolMessage):
            print("   ↳ " + str(m.content).replace("\n", "\n     "))


def main() -> None:
    """Vòng lặp chat."""
    graph = builder.compile(checkpointer=InMemorySaver())  # checkpointer: nhớ từng khách + cho phép interrupt
    ctx = Context()
    config = {"configurable": {"thread_id": str(uuid.uuid4())}}
    print(f"Agent Hải Phát ({ctx.model}, think={ctx.think}) — /don xem đơn · /moi khách mới · /thoat")
    while True:
        text = input("\nKhách: ").strip()
        if not text:
            continue
        if text == "/thoat":
            break
        if text == "/moi":
            config = {"configurable": {"thread_id": str(uuid.uuid4())}}
            print("— khách mới —")
            continue
        if text == "/don":
            print(D.tom_tat(graph.get_state(config).values.get("don")))
            continue

        truoc = len(graph.get_state(config).values.get("messages", []))
        t0 = time.time()
        kq = graph.invoke({"messages": [("user", text)]}, config, context=ctx)
        while "__interrupt__" in kq:  # agent gọi goi_nguoi → chờ nhân viên
            hoi = kq["__interrupt__"][0].value
            print(f"\n⚠️ CẦN NGƯỜI — {hoi['ly_do']}\n   câu nháp: {hoi['cau_nhap'] or '(không có)'}")
            tra_loi = input("Nhân viên (Enter = dùng câu nháp): ").strip() or hoi["cau_nhap"]
            kq = graph.invoke(Command(resume=tra_loi), config, context=ctx)
        in_cac_buoc(kq["messages"][truoc + 1 : -1])
        print(f"Bot ({time.time() - t0:.0f}s): {str(kq['messages'][-1].content).strip()}")


if __name__ == "__main__":
    main()
