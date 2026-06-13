# Convenience targets — works on Windows with `make` (Chocolatey: choco install make)
# or just copy/paste the underlying commands.

.PHONY: help install up down logs train test fmt lint clean

help:
	@echo "Targets:"
	@echo "  install      Create venv + install requirements"
	@echo "  up           Start Odoo + Postgres + pgAdmin via Docker"
	@echo "  down         Stop Docker stack"
	@echo "  logs         Tail Odoo logs"
	@echo "  train        Train all three models"
	@echo "  middleware   Start FastAPI middleware"
	@echo "  dashboard    Start Streamlit dashboard"
	@echo "  test         Run pytest"
	@echo "  fmt          Run ruff format"
	@echo "  lint         Run ruff check"
	@echo "  clean        Remove caches + artefacts"

install:
	python -m venv .venv
	. .venv/Scripts/activate && pip install -r requirements.txt

up:
	docker compose up -d

down:
	docker compose down

logs:
	docker compose logs -f odoo

train:
	python -m ml.sales_xgboost.train
	python -m ml.inventory_lstm.train
	python -m ml.maintenance_rf.train

middleware:
	uvicorn middleware.main:app --reload --port 8000

dashboard:
	streamlit run dashboards/streamlit_app.py

test:
	pytest tests/ -v

fmt:
	ruff format middleware extraction ml dashboards tests

lint:
	ruff check middleware extraction ml dashboards tests

clean:
	rm -rf .pytest_cache .ruff_cache __pycache__ */__pycache__ */*/__pycache__
	rm -rf ml/_artifacts/*
