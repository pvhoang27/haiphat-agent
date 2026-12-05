"""Giao diện web chat thử agent: `make ui` → http://localhost:8100.

Mỗi khách = 1 `thread_id`; lịch sử + đơn do checkpointer của LangGraph giữ (`graph.get_state`).
Agent gọi `goi_nguoi` → graph dừng (interrupt) → giao diện hiện khung cho nhân viên trả lời → `Command(resume=...)`.
"""

from __future__ import annotations

import time
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from pydantic import BaseModel

from .. import don as D
from ..context import Context
from ..graph import builder

graph = builder.compile(checkpointer=InMemorySaver())  # mất khi tắt server (đủ cho chat thử)
ctx = Context()
threads: dict[str, float] = {}  # tên khách → lần cập nhật cuối
app = FastAPI(title="Agent Hải Phát")


class Tin(BaseModel):
    """Nội dung gửi lên: tin khách hoặc câu nhân viên trả lời."""

    text: str


def _cfg(khach: str) -> dict:
    return {"configurable": {"thread_id": khach}, "recursion_limit": 25}


def _view(khach: str, giay: float | None = None) -> dict:
    """State của 1 khách → JSON cho giao diện: tin nhắn (kèm bước gọi tool), đơn, interrupt đang chờ."""
    st = graph.get_state(_cfg(khach))
    msgs = []
    for m in st.values.get("messages", []):
        if isinstance(m, HumanMessage):
            msgs.append({"role": "khach", "text": m.content})
        elif isinstance(m, AIMessage):
            for tc in m.tool_calls:
                msgs.append({"role": "tool_call", "name": tc["name"], "args": tc["args"]})
            if m.content:
                msgs.append({"role": "bot", "text": m.content})
        elif isinstance(m, ToolMessage):
            msgs.append({"role": "tool_kq", "name": m.name, "text": m.content})
    cho = st.interrupts[0].value if st.interrupts else None
    return {"khach": khach, "messages": msgs, "don": D.tom_tat(st.values.get("don")), "cho_nguoi": cho,
            "giay": giay}


def _chay(khach: str, dau_vao) -> dict:
    t0 = time.time()
    try:
        graph.invoke(dau_vao, _cfg(khach), context=ctx)
    except Exception as e:  # Ollama tắt, model lỗi…
        raise HTTPException(503, f"Agent lỗi: {type(e).__name__}: {e}") from e
    threads[khach] = time.time()
    return _view(khach, round(time.time() - t0, 1))


@app.get("/")
def index():
    """Trang chat."""
    return FileResponse(Path(__file__).with_name("index.html"))


@app.get("/api/info")
def info():
    """Model đang dùng."""
    return {"model": ctx.model, "think": ctx.think}


@app.get("/api/threads")
def ds_khach():
    """Danh sách khách, mới nhất trước."""
    return sorted(threads, key=threads.get, reverse=True)


@app.get("/api/threads/{khach}")
def xem(khach: str):
    """Lịch sử + đơn của 1 khách."""
    return _view(khach)


@app.post("/api/threads/{khach}/messages")
def tin_khach(khach: str, tin: Tin):
    """Khách gửi tin → agent chạy 1 lượt."""
    if graph.get_state(_cfg(khach)).interrupts:
        raise HTTPException(409, "Agent đang chờ nhân viên trả lời — trả lời ở khung CẦN NGƯỜI trước.")
    return _chay(khach, {"messages": [("user", tin.text)]})


@app.post("/api/threads/{khach}/resume")
def nhan_vien(khach: str, tin: Tin):
    """Nhân viên trả lời câu agent chuyển → agent chạy tiếp."""
    if not graph.get_state(_cfg(khach)).interrupts:
        raise HTTPException(409, "Không có câu nào đang chờ nhân viên.")
    return _chay(khach, Command(resume=tin.text))


@app.delete("/api/threads/{khach}")
def xoa(khach: str):
    """Xoá khách (cả lịch sử trong checkpointer)."""
    graph.checkpointer.delete_thread(khach)
    threads.pop(khach, None)
    return {"ok": True}
