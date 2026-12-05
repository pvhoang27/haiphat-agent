"""Hàm phụ."""

from __future__ import annotations

from langchain_core.language_models import BaseChatModel
from langchain_ollama import ChatOllama

from .context import Context


def load_chat_model(ctx: Context) -> BaseChatModel:
    """Chat model Ollama theo Context (chạy local, không gọi API trả phí)."""
    return ChatOllama(model=ctx.model, base_url=ctx.ollama_url, reasoning=ctx.think, temperature=0,
                      num_ctx=8192, keep_alive="30m")
