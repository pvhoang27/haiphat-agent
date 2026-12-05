"""Nối graph: thay model thật bằng model giả trả lời theo kịch bản (không cần Ollama).

Theo docs LangGraph (Test): mỗi test compile graph riêng với checkpointer.
"""

import importlib

import pytest
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command

from haiphat_agent.context import Context

G = importlib.import_module("haiphat_agent.graph")  # module graph.py (tên `graph` trong package là graph đã compile)
CFG = {"configurable": {"thread_id": "t"}}


class ModelGia(GenericFakeChatModel):
    def bind_tools(self, tools, **kw):
        return self


def goi(ten, args, i=1):
    return AIMessage("", tool_calls=[{"name": ten, "args": args, "id": f"c{i}"}])


@pytest.fixture
def agent(monkeypatch):
    """Trả hàm tạo graph với kịch bản model cho trước."""
    def tao(*tra_loi):
        model = ModelGia(messages=iter(tra_loi))
        monkeypatch.setattr(G, "load_chat_model", lambda ctx: model)
        return G.builder.compile(checkpointer=InMemorySaver())
    return tao


def test_bao_gia_gui_thang_cho_khach(agent):
    g = agent(goi("ghi_tam", {"ngang": 6, "cao": 2, "loai": "xám"}, 1), goi("bao_gia", {}, 2))
    kq = g.invoke({"messages": [("user", "ngang 6 cao 2 xám")]}, CFG, context=Context())
    assert kq["don"]["tams"][0]["ngang"] == 6
    assert "Tổng: 660.000 đồng" in kq["messages"][-1].content  # câu cuối = câu code soạn, LLM không viết lại


def test_bao_gia_goi_song_song_van_ket_thuc(agent):
    """Lỗi thật: model gọi bao_gia + ghi_thong_tin cùng lúc rồi tự viết thêm câu bịa."""
    song_song = AIMessage("", tool_calls=[{"name": "bao_gia", "args": {}, "id": "a"},
                                          {"name": "ghi_thong_tin", "args": {"ten": "tên người nhận"}, "id": "b"}])
    g = agent(goi("ghi_tam", {"ngang": 4, "cao": 3, "loai": "xám"}, 1), song_song, AIMessage("câu bịa"))
    kq = g.invoke({"messages": [("user", "cao 3 ngang 4 xám tính tiền")]}, CFG, context=Context())
    assert "Tổng: 660.000 đồng" in kq["messages"][-2].content or "660.000" in kq["messages"][-1].content
    assert all(m.content != "câu bịa" for m in kq["messages"]) and kq["don"]["ten"] is None


def test_don_nho_qua_cac_luot(agent):
    g = agent(goi("ghi_tam", {"ngang": 4, "cao": 3}, 1), AIMessage("hỏi loại"),
              goi("ghi_thong_tin", {"loai": "caro"}, 2), goi("bao_gia", {}, 3))
    g.invoke({"messages": [("user", "ngang 4 cao 3")]}, CFG, context=Context())
    kq = g.invoke({"messages": [("user", "caro")]}, CFG, context=Context())
    assert kq["don"]["tams"][0]["loai"] == "bạt trong suốt caro"


def test_goi_nguoi_interrupt(agent):
    g = agent(goi("goi_nguoi", {"ly_do": "xin giảm giá", "cau_nhap": "Dạ em hỏi lại ạ"}))
    kq = g.invoke({"messages": [("user", "bớt cho anh 50k")]}, CFG, context=Context())
    assert kq["__interrupt__"][0].value["ly_do"] == "xin giảm giá"
    kq = g.invoke(Command(resume="Dạ em giảm 20k ạ"), CFG, context=Context())
    assert kq["messages"][-1].content == "Dạ em giảm 20k ạ"  # câu nhân viên = câu gửi khách, kết thúc lượt


def test_chan_loi_lap(agent):
    g = agent(*[goi("ghi_tam", {"ngang": "4m", "cao": 3}, i) for i in range(5)])
    kq = g.invoke({"messages": [("user", "ngang 4m cao 3")]}, CFG, context=Context(max_tool_errors=3))
    assert "3 lần" in kq["__interrupt__"][0].value["ly_do"]

