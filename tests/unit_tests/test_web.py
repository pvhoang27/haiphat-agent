"""API giao diện web, model giả."""

import importlib

from fastapi.testclient import TestClient
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage

G = importlib.import_module("haiphat_agent.graph")
W = importlib.import_module("haiphat_agent.web.app")


class ModelGia(GenericFakeChatModel):
    def bind_tools(self, tools, **kw):
        return self


def goi(ten, args, i):
    return AIMessage("", tool_calls=[{"name": ten, "args": args, "id": f"c{i}"}])


def test_chat_va_cho_nguoi(monkeypatch):
    model = ModelGia(messages=iter([goi("ghi_tam", {"ngang": 4, "cao": 3, "loai": "xám"}, 1), goi("bao_gia", {}, 2),
                                    AIMessage("Dạ 660.000 đồng ạ"),
                                    goi("goi_nguoi", {"ly_do": "xin giảm giá", "cau_nhap": "Dạ em hỏi lại ạ"}, 3)]))
    monkeypatch.setattr(G, "load_chat_model", lambda ctx: model)
    c = TestClient(W.app)

    v = c.post("/api/threads/an/messages", json={"text": "cao 3 ngang 4 xám"}).json()
    assert [m["role"] for m in v["messages"]] == ["khach", "tool_call", "tool_kq", "tool_call", "tool_kq", "bot"]
    assert "ngang 4m × cao 3m" in v["don"] and v["cho_nguoi"] is None

    v = c.post("/api/threads/an/messages", json={"text": "bớt 50k"}).json()
    assert v["cho_nguoi"]["ly_do"] == "xin giảm giá"
    assert c.post("/api/threads/an/messages", json={"text": "?"}).status_code == 409  # đang chờ nhân viên

    v = c.post("/api/threads/an/resume", json={"text": "Dạ em giảm 20k ạ"}).json()
    assert v["messages"][-1] == {"role": "bot", "text": "Dạ em giảm 20k ạ"} and v["cho_nguoi"] is None
    assert c.get("/api/threads").json() == ["an"]
    c.delete("/api/threads/an")
    assert c.get("/api/threads/an").json()["messages"] == []
