.PHONY: setup seed dev smoke test

setup:
	cd backend && pip install -r requirements.txt
	cd frontend && npm install

seed:
	cd backend && python -m seed.run_all

dev:
	cd backend && uvicorn app.main:app --reload --port 8000 --workers 1

smoke:
	python scripts/smoke.py

test:
	cd backend && pytest
