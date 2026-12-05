"""STATE của agent — dữ liệu chạy qua graph và được checkpointer lưu theo từng khách (thread_id)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Annotated, Sequence

from langchain_core.messages import AnyMessage
from langgraph.graph import add_messages
from langgraph.managed import IsLastStep


@dataclass
class InputState:
    """Phần state nhận từ bên ngoài: tin nhắn + đơn đang có (nếu nơi gọi tự lưu đơn, vd giao diện chatbot).

    `add_messages` là reducer: tin mới được NỐI vào lịch sử (trùng id thì thay thế), không ghi đè cả danh sách.
    """

    messages: Annotated[Sequence[AnyMessage], add_messages] = field(default_factory=list)

    don: dict = field(default_factory=dict)
    """Đơn hàng đang dở (dạng dict của `haiphat_core.rules.Order`). Không có reducer → tool ghi đè cả đơn."""


@dataclass
class State(InputState):
    """State đầy đủ của agent."""

    is_last_step: IsLastStep = field(default=False)
    """Managed value của LangGraph: True ở bước cuối trước khi chạm recursion_limit."""
