"""Chạy model THẬT qua Ollama — chậm (vài phút trên laptop CPU): `make integration_tests`."""

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from haiphat_agent.context import Context
from haiphat_agent.graph import builder

pytestmark = pytest.mark.integration


def test_bao_gia_dung_tien():
    g = builder.compile(checkpointer=InMemorySaver())
    kq = g.invoke({"messages": [("user", "ngang 6m cao 2m bạt xám bao nhiêu tiền")]},
                  {"configurable": {"thread_id": "it"}}, context=Context())
    tool_goi = [tc["name"] for m in kq["messages"] for tc in getattr(m, "tool_calls", [])]
    assert "bao_gia" in tool_goi
    assert "660.000" in str(kq["messages"][-1].content)
