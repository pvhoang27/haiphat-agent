.PHONY: test integration_tests chat lint format

TEST_FILE ?= tests/unit_tests/

test:            ## test nhanh, không cần Ollama
	.venv/bin/python -m pytest $(TEST_FILE)

integration_tests:  ## chạy model thật qua Ollama (chậm)
	.venv/bin/python -m pytest tests/integration_tests

chat:            ## chat thử trong terminal
	.venv/bin/python -m haiphat_agent.chat

lint:
	.venv/bin/ruff check src tests

format:
	.venv/bin/ruff format src tests
	.venv/bin/ruff check --fix src tests
