"""CONTEXT — cấu hình truyền lúc chạy (`graph.invoke(..., context={...})`), không nằm trong state."""

from __future__ import annotations

import os
from dataclasses import MISSING, dataclass, field, fields

from . import prompts


@dataclass(kw_only=True)
class Context:
    """Cấu hình agent. Field không truyền vào thì lấy từ biến môi trường cùng tên viết HOA (MODEL, THINK…)."""

    system_prompt: str = field(default=prompts.SYSTEM_PROMPT, metadata={"description": "Prompt hệ thống."})
    model: str = field(default="qwen3:1.7b", metadata={"description": "Tên model trong Ollama."})
    think: bool = field(default=False, metadata={"description": "Bật chế độ suy nghĩ (reasoning) của qwen3."})
    ollama_url: str = field(default="http://localhost:11434", metadata={"description": "Địa chỉ Ollama."})
    max_tool_errors: int = field(default=3, metadata={"description": "Tool lỗi bấy nhiêu lần/lượt → chuyển người."})

    def __post_init__(self) -> None:
        """Lấy giá trị từ biến môi trường cho các field còn để mặc định."""
        for f in fields(self):
            if f.default is MISSING or getattr(self, f.name) != f.default:
                continue
            env = os.environ.get(f.name.upper())
            if env is None:
                continue
            kieu = type(f.default)
            setattr(self, f.name, env.strip().lower() in ("1", "true", "yes") if kieu is bool else kieu(env))
