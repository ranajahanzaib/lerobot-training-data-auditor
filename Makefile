.PHONY: setup dev test lint build audit-top50 report db-upgrade
setup:
	uv sync --extra dev --extra parquet --locked
	pnpm install --frozen-lockfile

dev:
	pnpm --dir apps/web dev

test:
	uv run --locked pytest

lint:
	uv run --locked ruff check packages/auditor apps/api tests scripts migrations
	uv run --locked ruff format --check packages/auditor apps/api tests scripts migrations

build:
	pnpm --dir apps/web build

audit-top50:
	uv run --locked python scripts/snapshot_top50.py
	uv run --locked python scripts/build_top50_audit.py
	uv run --locked python scripts/render_top50.py
	cp reports/top-50-lerobot-audit.json apps/web/public/top-50.json

db-upgrade:
	uv run --locked alembic upgrade head

report:
	uv run --locked robotledger report reports/audit.json --out reports/audit.md
