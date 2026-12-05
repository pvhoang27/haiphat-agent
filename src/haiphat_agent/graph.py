"""Graph ReAct: LLM ⇄ tools, tới khi LLM trả lời chữ (hoặc nhân viên trả lời qua goi_nguoi).

    START → call_model ─(tool_calls)→ tools ─(chưa xong)→ call_model …
                  └─(không)→ END         └─(bao_gia / nhân viên đã gửi câu cho khách)→ END

`graph` không gắn checkpointer (LangGraph server tự lo, langgraph.json trỏ vào đây). Chạy local thì
`builder.compile(checkpointer=InMemorySaver())` — cần để nhớ từng khách và dùng `interrupt`.
"""

from __future__ import annotations

from typing import Literal

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.graph import START, StateGraph
from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from . import don as D
from .context import Context
from .state import InputState, State
from .tools import TOOLS
from .utils import load_chat_model


def so_loi_luot_nay(messages) -> int:
    """Số kết quả tool báo lỗi kể từ tin khách mới nhất."""
    n = 0
    for m in reversed(messages):
        if isinstance(m, HumanMessage):
            break
        if isinstance(m, ToolMessage) and (m.status == "error" or str(m.content).startswith(("LỖI", "Error"))):
            n += 1
    return n


def _chuyen_nguoi(state: State, ly_do: str) -> dict:
    """Không gọi LLM nữa, tạo sẵn 1 lần gọi tool goi_nguoi (→ interrupt chờ nhân viên)."""
    return {"messages": [AIMessage("", tool_calls=[{"name": "goi_nguoi", "id": f"tu_dong_{len(state.messages)}",
                                                     "args": {"ly_do": ly_do, "cau_nhap": ""}}])]}


def call_model(state: State, runtime: Runtime[Context]) -> dict:
    """Gọi LLM: prompt hệ thống (kèm đơn hiện tại) + lịch sử chat → câu trả lời hoặc yêu cầu gọi tool."""
    ctx = runtime.context
    if so_loi_luot_nay(state.messages) >= ctx.max_tool_errors:  # model nhỏ hay lặp 1 lỗi mãi
        return _chuyen_nguoi(state, f"agent gọi tool lỗi {ctx.max_tool_errors} lần liền")

    model = load_chat_model(ctx).bind_tools(TOOLS)
    system = ctx.system_prompt.format(don=D.tom_tat(state.don))
    response = model.invoke([{"role": "system", "content": system}, *state.messages])

    if state.is_last_step and response.tool_calls:  # sắp chạm recursion_limit mà vẫn muốn gọi tool
        return _chuyen_nguoi(state, "agent chạy quá nhiều bước")
    return {"messages": [response]}


def route_model_output(state: State) -> Literal["__end__", "tools"]:
    """Sau call_model: có tool_calls → chạy tools, không → kết thúc lượt."""
    last = state.messages[-1]
    if not isinstance(last, AIMessage):
        raise ValueError(f"Cần AIMessage sau call_model, nhận {type(last).__name__}")
    return "tools" if last.tool_calls else "__end__"


def route_tools_output(state: State) -> Literal["__end__", "call_model"]:
    """Sau tools: có tool đã gửi câu thẳng cho khách (bao_gia, goi_nguoi) → kết thúc lượt; không → quay về LLM."""
    for m in reversed(state.messages):
        if isinstance(m, AIMessage):
            return "call_model" if m.tool_calls else "__end__"
    return "call_model"


builder = StateGraph(State, input_schema=InputState, context_schema=Context)
builder.add_node(call_model)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_edge(START, "call_model")
builder.add_conditional_edges("call_model", route_model_output)
builder.add_conditional_edges("tools", route_tools_output)

graph = builder.compile(name="Hải Phát Agent")
