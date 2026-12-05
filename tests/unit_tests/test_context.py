from haiphat_agent.context import Context


def test_mac_dinh_va_bien_moi_truong(monkeypatch):
    monkeypatch.setenv("MODEL", "qwen3:4b")
    monkeypatch.setenv("THINK", "1")
    c = Context()
    assert c.model == "qwen3:4b" and c.think is True


def test_tham_so_thang_bien_moi_truong(monkeypatch):
    monkeypatch.setenv("MODEL", "qwen3:4b")
    assert Context(model="qwen3:8b").model == "qwen3:8b"
