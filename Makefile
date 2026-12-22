.PHONY: help dev-engine dev-workbench dev-studio verify verify-backend verify-workbench verify-studio

help:
	@echo "AgenticHub — Forward-Deployed Engineering Platform"
	@echo ""
	@echo "  make dev-engine      Start FastAPI ADLC Engine on :8000"
	@echo "  make dev-workbench   Start Live Ops Workbench on :3001"
	@echo "  make dev-studio      Start Public SSG Studio/Portfolio on :3000"
	@echo "  make verify          Run offline verification pyramid (no paid LLM calls)"

dev-engine:
	uv run uvicorn adlc_core.api:app --reload --port 8000

dev-workbench:
	cd apps/workbench && npm run dev

dev-studio:
	cd apps/studio && npm run dev

verify: verify-backend verify-workbench verify-studio

verify-backend:
	uv run ruff check .
	uv run mypy src packs
	uv run pytest

verify-workbench:
	cd apps/workbench && npm run typecheck && npm run lint && npm run test && npm run build

verify-studio:
	cd apps/studio && npm run lint && npm run test && npm run build
