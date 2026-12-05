.PHONY: test integration_tests chat ui lint format

THINK ?= 1   # qwen3 1.7B tắt thinking thì gần như không gọi tool
export THINK

TEST_FILE ?= tests/unit_tests/

test:            ## test nhanh, không cần Ollama
	.venv/bin/python -m pytest $(TEST_FILE)

integration_tests:  ## chạy model thật qua Ollama (chậm)
	.venv/bin/python -m pytest tests/integration_tests

chat:            ## chat thử trong terminal
	.venv/bin/python -m haiphat_agent.chat

ui:              ## giao diện web: http://localhost:8100
	.venv/bin/uvicorn haiphat_agent.web.app:app --port 8100

lint:
	.venv/bin/ruff check src tests

format:
	.venv/bin/ruff format src tests
	.venv/bin/ruff check --fix src tests
