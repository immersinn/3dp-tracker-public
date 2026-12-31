.PHONY: dev-backend dev-frontend dev test scan migrate-status docker-up docker-down docker-build

dev-backend:
	LINEAGE_DB=lineage.db uv run uvicorn lineage.api:app --reload --port 8000 --app-dir src

dev-frontend:
	cd ../print-lineage-ui && pnpm dev

dev:
	@echo "Start backend: make dev-backend"
	@echo "Start frontend: make dev-frontend"
	@echo "Or: make docker-up (from tools/ directory)"

test:
	uv run pytest tests/ -v

scan:
	@if [ -z "$(DIR)" ]; then echo "Usage: make scan DIR=/path/to/directory"; exit 1; fi
	uv run lineage scan $(DIR)

migrate-status:
	LINEAGE_DB=${LINEAGE_DB:-lineage.db} uv run python scripts/migrate_project_status.py

docker-build:
	docker compose -f ../docker-compose.yml build

docker-up:
	docker compose -f ../docker-compose.yml up

docker-down:
	docker compose -f ../docker-compose.yml down
