# CampusPulse — AI-Powered Campus Issue Management System

CampusPulse is a full-stack campus complaint management platform with **three dedicated portals** (**Student**, **Department**, and **Admin**), **locally trained GPU/CPU NLP models** for department classification and problem summarization, **PostgreSQL** persistence, and **JWT authentication**.

## Project Structure

- `data/complaints_dataset.csv` — 3,000-row labeled campus complaint dataset
- `backend/` — FastAPI + SQLAlchemy + PostgreSQL + PyTorch/Transformers + JWT Auth
  - `backend/train_models.py` — GPU training script for `distilbert-base-uncased` (Department Classifier) & `google/flan-t5-small` (Problem Description Summarizer)
  - `backend/trained_models/` — Saved fine-tuned model weights and evaluation metrics
- `frontend/` — React.js (Vite) single-page application for Student, Department, and Admin portals
- `CREDENTIALS.txt` — Pre-seeded Admin and Department Staff login credentials
- `CampusPulse_Postman_Collection.json` — Ready-to-import Postman API collection

## Quick Start

### 1. Train Local Models on GPU (already trained if `backend/trained_models/` exists)

```powershell
cd S:\projects\CampusPulse\backend
.\myenv\Scripts\python.exe train_models.py
```

### 2. Backend (FastAPI + PostgreSQL)

Ensure PostgreSQL is running (configured in `backend/.env` for `localhost:5433`, database `campuspulse`).

```powershell
cd S:\projects\CampusPulse\backend
.\myenv\Scripts\python.exe init_db.py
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
