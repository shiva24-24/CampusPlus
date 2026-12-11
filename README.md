# CampusPulse — AI-Powered Campus Issue Management System

CampusPulse is a full-stack campus complaint management platform with **three dedicated portals** (**Student**, **Department**, and **Admin**), **locally trained GPU/CPU NLP models** (`DistilBERT` + `Flan-T5-small`), **PostgreSQL** persistence, and **JWT authentication**.

## Project Structure

```text
CampusPulse/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, bcrypt/JWT security, RBAC dependencies
│   │   ├── db/            # SQLAlchemy engine, session, seeding
│   │   ├── models/        # ORM models (Department, User, Complaint, StatusHistory)
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # Local GPU AI service & shared complaint/analytics service
│   │   ├── routers/       # Thin FastAPI routers (auth, student, department, admin)
│   │   └── main.py        # FastAPI entrypoint & startup model preload
│   ├── scripts/
│   │   ├── init_db.py     # Create PostgreSQL tables & seed default accounts
│   │   └── train_models.py# Train DistilBERT & Flan-T5-small on GPU
│   ├── trained_models/    # Saved fine-tuned weights, tokenizers & training metrics
│   ├── .env.example
│   └── requirements.txt
├── frontend/
│   └── src/
│       ├── api/           # Centralized REST API client & token storage
│       ├── components/
│       │   ├── common/    # Navbar, Badges, KpiCard, ComplaintFilters
│       │   └── complaints/# ComplaintModal (details, actions & timeline)
│       ├── portals/       # AuthPortal, StudentPortal, DepartmentPortal, AdminPortal
│       ├── styles/        # Modular CSS (variables, auth, layout, tables-modal)
│       └── utils/         # Formatters & status constants
├── data/
│   └── complaints_dataset.csv
├── docs/
│   ├── CampusPulse_Project_Documentation.pdf
│   └── CampusPulse_Postman_Collection.json
└── CREDENTIALS.txt
```

## Quick Start

### 1. Train Local Models on GPU (already trained if `backend/trained_models/` exists)

```powershell
cd S:\projects\CampusPulse\backend
.\myenv\Scripts\python.exe scripts\train_models.py
```

### 2. Backend (FastAPI + PostgreSQL)

Ensure PostgreSQL is running (configured in `backend/.env`; see `backend/.env.example`).

```powershell
cd S:\projects\CampusPulse\backend
.\myenv\Scripts\python.exe scripts\init_db.py
.\myenv\Scripts\uvicorn.exe app.main:app --reload --port 8000
```

- API Base URL: `http://127.0.0.1:8000`
- Swagger UI: `http://127.0.0.1:8000/docs`

### 3. Frontend (React + Vite)

```powershell
cd S:\projects\CampusPulse\frontend
npm install
npm run dev
```

- Frontend URL: `http://localhost:5173`
