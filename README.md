# FirstGear Ops

Driving School Management System (FirstGear Driving School, Pune).

## Quick Start

```bash
# Backend
cd backend
pip install -r requirements.txt
python -m seed.run_all
uvicorn app.main:app --reload --port 8000 --workers 1

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```
