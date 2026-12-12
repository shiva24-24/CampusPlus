# CampusPlus — AI-Powered Campus Issue Management System

**Author:** shiva  
**Repository:** [github.com/shiva24-24/CampusPlus](https://github.com/shiva24-24/CampusPlus.git)

CampusPlus is a full-stack campus complaint management platform with **three dedicated portals** (**Student**, **Department**, and **Admin**), **locally trained GPU/CPU NLP models** (`DistilBERT` + `Flan-T5-small`), **PostgreSQL** persistence, and **JWT authentication**.

---

## Table of Contents

1. [Guide for New Users (What CampusPlus Does)](#1-guide-for-new-users-what-campusplus-does)
2. [End-to-End System Flow](#2-end-to-end-system-flow)
3. [Project Structure](#3-project-structure)
4. [System Components](#4-system-components)
5. [Algorithms, Models & Implementation Details](#5-algorithms-models--implementation-details)
6. [Training & Evaluation Benchmarks](#6-training--evaluation-benchmarks)
7. [Requirements & Prerequisites](#7-requirements--prerequisites)
8. [Quick Start](#8-quick-start)
9. [API & Documentation References](#9-api--documentation-references)

---

## 1. Guide for New Users (What CampusPlus Does)

In traditional college campuses, students often do not know which department handles an issue (tuition billing vs. campus Wi-Fi vs. hostel maintenance vs. mental health counselling) and receive no ticket ID or status updates after reporting a concern.

CampusPlus solves this with three role-isolated web portals across **four campus departments**:

1. **Student Portal**
   - Register an account (with optional student roll/ID number) and log in securely.
   - Choose **General Campus Support** (automatic AI department routing) or **Mental Health Support** (stress, academic pressure, anxiety, sleep difficulties, emotional distress, or counselling requests).
   - Receive an automatically generated request ID (`CP-YYYY-XXXX`), assigned department, problem category, priority level (`Normal` / `High` / `Urgent`), and concise problem summary.
   - Select and book available **counselling appointment slots**, read counsellor session notes, request **follow-up appointments**, and track live status updates (`Assigned` → `Under Review` → `In Progress` → `Resolved`).
2. **Department Portal** *(Finance Department, Technical Support Department, Hostel Administration Department, Mental Health Support Department)*
   - Staff log in using department-specific credentials (stored locally in `CREDENTIALS.txt`).
   - View **only** requests assigned to their own department (enforced strictly at the API layer; cross-department access returns `403 Forbidden`).
   - Inspect student contact details, original submission text, problem category/priority, and summarized description.
   - For **Mental Health Support Department**: assign a counsellor, publish/remove available counselling slots (`In-Person` / `Online Video`), record session completion with confidential progress notes, and handle follow-up requests.
3. **Admin Portal**
   - Monitor all complaints and support requests across all **four** departments from a centralized dashboard.
   - View system-wide KPIs and per-department status breakdowns (`Assigned`, `Under Review`, `In Progress`, `Resolved`).
   - Filter requests by department, status, or keyword/category search.
   - Reassign misrouted requests to another department or update status—every change is recorded in `complaint_status_history`.

---

## 2. End-to-End System Flow
```mermaid
flowchart LR
    S["Student Portal<br/>General or Mental Health Request"] --> API["FastAPI Backend<br/>POST /api/student/complaints"]
    API --> CLF["Local GPU Model 1<br/>DistilBERT 4-Class Classifier"]
    API --> SUM["Local GPU Model 2<br/>Flan-T5-small Seq2Seq Summarizer"]
    CLF -->|"Department + Category + Priority"| SVC["Complaint & Counselling Service<br/>Generates CP-YYYY-XXXX"]
    SUM -->|"Clear Problem Description"| SVC
    SVC --> DB["PostgreSQL<br/>complaints + status_history + counselling_slots"]
    DB -->|"Department-Scoped Queue & Slots"| D["Department Portal<br/>Status, Counsellor & Session Notes"]
    DB -->|"All Requests & Stats"| A["Admin Portal<br/>Monitors, Filters & Reassigns"]
    D -->|"POST /counselling/slots & PATCH /complete"| DB
    S -->|"POST /book-slot & POST /follow-up"| DB
    DB -->|"Live Timeline & Appointment Details"| S
```

### Step-by-Step Request & Counselling Lifecycle
1. **Authentication**: User submits credentials to `POST /api/auth/login` (or registers via `POST /api/auth/student/register`). FastAPI verifies the `bcrypt` password hash and returns a signed `HS256` JWT token.
2. **Startup Migration & Model Preload**: On backend boot (`lifespan` in `backend/app/main.py`), `initialize_database()` creates tables, applies idempotent `ALTER TABLE` upgrades, and seeds all 4 departments + initial counselling slots; `preload_models()` loads both fine-tuned Transformer models from `backend/trained_models/` onto the CUDA GPU (or CPU fallback).
3. **Request Submission**: Student selects **General Campus Support** or **Mental Health Support** (`preferred_department` optional) and posts `complaint_text` to `POST /api/student/complaints`.
4. **Local AI Analysis (`app/services/ai_service.py`)**:
   - `DistilBERT` classifies the text into one of 4 departments (`Finance Department`, `Technical Support Department`, `Hostel Administration Department`, `Mental Health Support Department`).
   - `Flan-T5-small` (with prefix `"summarize complaint: "`) generates `clear_description`.
   - `infer_problem_category()` and `infer_priority()` extract structured `problem_category` (e.g., `Academic Stress`, `Sleep Difficulties`, `Stress & Anxiety`, `Network & Wi-Fi`) and `priority` (`Normal`, `High`, `Urgent`).
5. **Atomic ID & Audit Persistence**: `create_student_complaint()` inserts the `Complaint` row, calls `db.flush()` to obtain the PostgreSQL primary key `id`, formats `complaint_code = f"CP-{year}-{id:04d}"`, writes the initial `ComplaintStatusHistory` entry (`Assigned`), and commits.
6. **Counsellor Assignment & Slot Publishing (Mental Health Workflow)**:
   - Mental Health staff inspect the request, assign a counsellor (`PATCH /api/department/complaints/{complaint_code}/assign-counsellor`), and publish available timeslots (`POST /api/department/counselling/slots`).
7. **Student Appointment Booking**: Student views available slots (`GET /api/student/counselling/slots`) and selects/books a slot (`POST /api/student/complaints/{complaint_code}/book-slot`), transitioning the request to `In Progress`.
8. **Counselling Session Completion & Follow-Up**: After the session, staff record completion and progress notes (`PATCH /api/department/counselling/slots/{slot_id}/complete`). Students view appointment details/notes in real time and can request another session (`POST /api/student/complaints/{complaint_code}/follow-up`).
9. **Admin Oversight**: Admin monitors `GET /api/admin/stats` and `GET /api/admin/complaints` across all 4 departments and can reassign requests (`PATCH /api/admin/complaints/{complaint_code}/reassign`).

---

## 3. Project Structure

```text
CampusPulse/
├── backend/
│   ├── app/
│   │   ├── core/          # Config, bcrypt/JWT security, RBAC dependencies
│   │   ├── db/            # SQLAlchemy engine, session, seeding
│   │   ├── models/        # ORM models (Department, User, Complaint, StatusHistory, CounsellingSlot)
│   │   ├── schemas/       # Pydantic request/response schemas
│   │   ├── services/      # Local GPU AI service & shared complaint/counselling service
│   │   ├── routers/       # Thin FastAPI routers (auth, student, department, admin)
│   │   └── main.py        # FastAPI entrypoint, idempotent DB upgrade & model preload
│   ├── scripts/
│   │   ├── init_db.py     # Create PostgreSQL tables & seed default accounts + slots
│   │   ├── generate_mental_health_data.py # Synthesize 1,000 Mental Health Support samples
│   │   └── train_models.py# Train 4-class DistilBERT & Flan-T5-small on GPU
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

---

## 4. System Components

### A. Backend Components (`backend/app/`)
| Module | Responsibility |
|---|---|
| `core/config.py` | Loads PostgreSQL credentials, JWT settings, `MODELS_DIR`, `DATA_DIR`, and `CORS_ORIGINS` from `backend/.env`. |
| `core/security.py` | `bcrypt` password hashing/verification (`hash_password`, `verify_password`) and JWT creation/decoding (`create_access_token`, `decode_access_token`). |
| `core/dependencies.py` | FastAPI `Depends` guards: `get_current_user`, `require_student`, `require_department`, `require_admin`. |
| `db/database.py` | Configures SQLAlchemy engine (`postgresql+psycopg://...`, `pool_pre_ping=True`), `SessionLocal`, `Base`, and `get_db`. |
| `db/seed.py` | Idempotently seeds all 4 departments (`FIN`, `TECH`, `HOSTEL`, `MENTAL`), 4 department staff accounts, 1 admin account, and initial `CounsellingSlot` openings. |
| `models/department.py` | `Department` ORM table (`id`, `name`, `code`, `description`, `created_at`). |
| `models/user.py` | `User` ORM table (`id`, `full_name`, `email`, `password_hash`, `role`, `student_roll_no`, `department_id`, `created_at`). |
| `models/complaint.py` | `Complaint` (`complaint_code`, `original_text`, `clear_description`, `ai_identified_department`, `problem_category`, `priority`, `assigned_counsellor`, `followup_requested`, `status`) and `ComplaintStatusHistory`. |
| `models/counselling_slot.py` | `CounsellingSlot` ORM table (`counsellor_name`, `slot_date`, `start_time`, `end_time`, `session_mode`, `status`, `complaint_id`, `student_id`, `session_notes`). |
| `schemas/*.py` | Strict Pydantic v2 validation models (`auth.py`, `department.py`, `complaint.py`, `admin.py`) covering complaints, counselling slots, session completion, and follow-ups. |
| `services/ai_service.py` | Singleton `LocalComplaintModels` loader and GPU/CPU inference pipeline for 4-class `DistilBERT`, `Flan-T5-small`, `infer_problem_category()`, and `infer_priority()`. |
| `services/complaint_service.py` | Shared query builder (`base_complaint_query`), uniform filtering (`apply_complaint_filters`), serialization, complaint creation, counselling slot lifecycle (`create`, `book`, `complete`, `follow-up`), reassignment, and admin analytics. |
| `routers/*.py` | Thin HTTP controllers (`auth_router.py`, `student_router.py`, `department_router.py`, `admin_router.py`). |

### B. Frontend Components (`frontend/src/`)
| Component / File | Responsibility |
|---|---|
| `api/client.js` | Fetch wrapper injecting `Authorization: Bearer <token>`, handling `localStorage` session persistence, complaints, counselling slots, booking, session completion, and follow-up calls. |
| `utils/formatters.js` | Shared `STATUS_LIST` and `formatDateTime()` helper. |
| `components/common/Navbar.jsx` | Sticky top bar displaying brand, role badge, user profile chip, and Sign Out button. |
| `components/common/Badges.jsx` | Color-coded `StatusBadge`, `DepartmentBadge` (including `Mental Health Support Department`), `PriorityBadge`, and `CategoryBadge`. |
| `components/common/KpiCard.jsx` | Reusable dashboard metric card used across all three portals. |
| `components/common/ComplaintFilters.jsx` | Reusable status pill bar and keyword search box. |
| `components/complaints/ComplaintModal.jsx` | Slide-over drawer showing details, original vs. clear description, Mental Health slot booking picker, counsellor assignment, session completion notes form, follow-up trigger, and status timeline. |
| `portals/AuthPortal.jsx` | Minimal centered login gateway with Student / Department / Admin tabs and Student registration toggle. |
| `portals/StudentPortal.jsx` | Student KPIs, General vs. Mental Health request form, routing summary card, slot booking access, and filterable request tracker. |
| `portals/DepartmentPortal.jsx` | Department-scoped KPIs, request queue, and (for Mental Health staff) Counselling Appointment Slots management panel. |
| `portals/AdminPortal.jsx` | System KPIs, 4-department statistics cards with stacked progress bars, cross-department filterable table, and reassignment controls. |
| `styles/*.css` | Modular stylesheets (`variables.css`, `auth.css`, `layout.css`, `tables-modal.css`) imported via `index.css`. |

---

## 5. Algorithms, Models & Implementation Details

### 5.1 Dataset Preparation (`data/complaints_dataset.csv`)
- **Size & Balance**: `4,000` labeled records (`CMP-0001` to `CMP-4000`), balanced across all four classes (`1,000` Finance, `1,000` Technical Support, `1,000` Hostel Administration, `1,000` Mental Health Support generated by `backend/scripts/generate_mental_health_data.py`).
- **Columns**: `complaint_id`, `complaint_text`, `department`, `clear_problem_description`.
- **Splitting Strategy** (`backend/scripts/train_models.py`): Stratified `85% / 15%` split using `sklearn.model_selection.train_test_split(..., test_size=0.15, random_state=42, stratify=departments)` producing **`3,400` training rows** and **`600` held-out validation rows** (`150` per department).

### 5.2 Model 1 — Department Classification (`distilbert-base-uncased`)
- **Where Used**:
  - Trained in `train_classifier()` inside `backend/scripts/train_models.py`.
  - Saved to `backend/trained_models/department_classifier/`.
  - Loaded once at startup and executed on every new complaint in `LocalComplaintModels.predict()` inside `backend/app/services/ai_service.py`.
- **Architecture & Algorithm**:
  - Base model: **DistilBERT** (`distilbert-base-uncased`), a 6-layer, 768-hidden, 12-head distilled Transformer encoder (~66M parameters) with a 4-class sequence classification head (`id2label` / `label2id` mapped to all 4 departments).
  - Input tokenization: WordPiece tokenizer with `truncation=True`, `padding="max_length"`, `max_length=192`.
  - Loss function: Multi-class Cross-Entropy loss over the 4 department logits.
  - Optimization: `AdamW` (`lr=3e-5`, `weight_decay=0.01`), `batch_size=16` (train) / `32` (val), `4` epochs, linear learning rate scheduler with `10%` warmup steps (`get_linear_schedule_with_warmup`).
  - Precision & Hardware Acceleration: Trained on CUDA (`NVIDIA GeForce RTX 2050`) using PyTorch Automatic Mixed Precision (`torch.amp.autocast("cuda")` + `torch.amp.GradScaler("cuda")`).
  - Model Selection: Evaluated on the 600-row validation set after every epoch and saved only when validation **Macro-F1** improves or ties best.
  - Inference (`ai_service.py`): Runs under `torch.no_grad()`, applies `torch.argmax(logits, dim=-1)`, and normalizes through `_normalize_department()` against `VALID_DEPARTMENTS`.

### 5.3 Model 2 — Clear Problem Description Generation (`google/flan-t5-small`)
- **Where Used**:
  - Trained in `train_summarizer()` inside `backend/scripts/train_models.py`.
  - Saved to `backend/trained_models/problem_summarizer/`.
  - Loaded once at startup and executed in `LocalComplaintModels.predict()` inside `backend/app/services/ai_service.py`.
- **Architecture & Algorithm**:
  - Base model: **Flan-T5-small** (`google/flan-t5-small`), an instruction-tuned encoder-decoder Sequence-to-Sequence Transformer (~80M parameters).
  - Prompting & Tokenization: Prepends task prefix `"summarize complaint: "` to `complaint_text` (`max_input_len=192`); target `clear_problem_description` is tokenized with `max_target_len=96`. Padding token IDs in target labels are masked to `-100` so Cross-Entropy loss ignores padding positions.
  - Optimization: `AdamW` (`lr=3e-4`, `weight_decay=0.01`), `batch_size=8` with `gradient_accumulation_steps=2` (effective batch size `16`), `5` epochs, gradient norm clipping (`clip_grad_norm_`, max norm `1.0`), and linear warmup (`8%` of total steps). Trained in `fp32` to avoid T5 `fp16` activation overflow while fitting comfortably within 4 GB VRAM.
  - Model Selection: Best checkpoint selected by lowest held-out validation loss; generation quality evaluated on a 60-sample validation slice using unigram token F1 (`_token_f1()`).
  - Inference (`ai_service.py`): Runs under `torch.no_grad()` using **beam search decoding** (`num_beams=2`, `max_new_tokens=80`, `early_stopping=True`), followed by whitespace and terminal punctuation normalization.

### 5.4 Category Extraction, Priority Scoring & Slot Concurrency
- **Category & Priority Extraction (`app/services/ai_service.py`)**: After Transformer classification, `infer_problem_category()` maps domain-specific issues (e.g., `Academic Stress`, `Sleep Difficulties`, `Loneliness & Isolation`, `Emotional Distress`, `Stress & Anxiety`, `Personal Coping Support`, `Counselling Request` for Mental Health Support) and `infer_priority()` assigns `Normal`, `High`, or `Urgent` based on clinical/operational severity indicators.
- **Appointment Slot Lifecycle (`app/services/complaint_service.py`)**: Enforces single-booking integrity (`409 Conflict` if a slot is no longer `Available`), automatically links counsellor name & transitions status to `In Progress`, records session progress notes upon completion, and supports follow-up re-requests.

### 5.5 Security, RBAC & Atomic ID Algorithms
- **Password Hashing (`app/core/security.py`)**: Uses `bcrypt.hashpw()` with a per-password random salt (`bcrypt.gensalt()`) and constant-time comparison (`bcrypt.checkpw()`).
- **Stateless JWT & RBAC (`app/core/security.py`, `app/core/dependencies.py`)**: Signs tokens with `HS256` (`sub=str(user_id)`, `role`, `exp`). Route dependencies enforce `student`, `department`, and `admin` roles; `department_router.py` additionally enforces `complaint.department_id == current_user.department_id` (`403 Forbidden` otherwise).
- **Atomic Complaint Code Generation (`app/services/complaint_service.py`)**: Inserts the complaint row, runs `db.flush()` to obtain the PostgreSQL auto-incremented `id`, and formats `CP-{year}-{complaint.id:04d}` inside the same transaction so concurrent submissions never collide.

---

## 6. Training & Evaluation Benchmarks

All training metrics below are recorded in `backend/trained_models/training_metrics.json` from executing `scripts/train_models.py` on **NVIDIA GeForce RTX 2050** (`PyTorch 2.6.0+cu124`, `CUDA 12.4`, `4,000` rows: `train=3,400`, `val=600`).

### 6.1 Department Classifier (`distilbert-base-uncased`)
| Epoch | Train Loss | Validation Accuracy | Validation Macro F1 |
|---|---|---|---|
| 1 / 4 | `0.3681` | `1.0000` | `1.0000` |
| 2 / 4 | `0.0059` | `1.0000` | `1.0000` |
| 3 / 4 | `0.0027` | `1.0000` | `1.0000` |
| 4 / 4 | `0.0020` | `1.0000` | `1.0000` |

- **Total Training Time**: `277.39 seconds` (~4.6 minutes)
- **Held-Out Validation Set (`600` samples)**:
  - `Finance Department`: Precision `1.0000` | Recall `1.0000` | F1 `1.0000` (`support = 150`)
  - `Technical Support Department`: Precision `1.0000` | Recall `1.0000` | F1 `1.0000` (`support = 150`)
  - `Hostel Administration Department`: Precision `1.0000` | Recall `1.0000` | F1 `1.0000` (`support = 150`)
  - `Mental Health Support Department`: Precision `1.0000` | Recall `1.0000` | F1 `1.0000` (`support = 150`)

### 6.2 Problem Summarizer (`google/flan-t5-small`)
| Epoch | Train Loss | Validation Loss |
|---|---|---|
| 1 / 5 | `0.8884` | `0.0637` |
| 2 / 5 | `0.1013` | `0.0083` |
| 3 / 5 | `0.0359` | `0.0035` |
| 4 / 5 | `0.0200` | `0.0024` |
| 5 / 5 | `0.0150` | **`0.0022`** |

- **Total Training Time**: `880.93 seconds` (~14.7 minutes)
- **Best Validation Loss**: `0.0022`
- **Validation Token F1 (60-sample slice)**: `1.0000`

### 6.3 Verified Unseen Inference Samples (CUDA)
| Unseen Student Input | Predicted Department | Generated Problem Description | Category / Priority |
|---|---|---|---|
| *"I have a lot of academic pressure because of my upcoming exams. I am unable to concentrate on my studies, and I feel stressed every day. I need someone to guide me."* | `Mental Health Support Department` | *Student is experiencing academic pressure from upcoming exams, causing daily stress and difficulty concentrating.* | `Academic Stress` / `Normal` |
| *"I paid my semester tuition fee twice via UPI and need a refund for the duplicate payment."* | `Finance Department` | *(E2E Verified Summary)* | `Refund & Overcharge` / `Normal` |
| *"The Wi-Fi in Block C lab keeps disconnecting and the projector HDMI port is broken."* | `Technical Support Department` | *(E2E Verified Summary)* | `Network & Wi-Fi` / `Normal` |
| *"The bathroom tap in Hostel Room 214 is leaking and the hot water geyser is not working."* | `Hostel Administration Department` | *(E2E Verified Summary)* | `Water & Plumbing` / `Normal` |

---

## 7. Requirements & Prerequisites

### System & Hardware Requirements
- **OS**: Windows 10/11 (or Linux/macOS with matching Python/Node setup)
- **Python**: `3.12+` / `3.13` (project virtual environment `backend/myenv` uses Python `3.13.5`)
- **Node.js & npm**: Node `v24+` / npm `11+` (or Node `18+` LTS)
- **Database**: PostgreSQL (configured for `localhost:5433`, database `campuspulse`)
- **GPU (Recommended for training & fast inference)**: NVIDIA CUDA-capable GPU (verified on **NVIDIA GeForce RTX 2050**, 4 GB VRAM, CUDA 12.4/12.7); CPU fallback is automatic during inference if CUDA is unavailable.

### Backend Dependencies (`backend/requirements.txt`)
- Web & Database: `fastapi>=0.115.0`, `uvicorn>=0.30.0`, `sqlalchemy>=2.0.30`, `psycopg[binary]>=3.2.0`, `pydantic>=2.7.0`, `python-dotenv>=1.0.1`
- Auth & Security: `python-jose[cryptography]>=3.3.0`, `bcrypt>=4.1.0`, `python-multipart>=0.0.9`
- ML & GPU Inference: `torch>=2.5.0` (installed with CUDA `2.6.0+cu124`), `transformers>=4.46.0`, `accelerate>=1.0.0`, `scikit-learn>=1.5.0`, `sentencepiece>=0.2.0`, `protobuf>=5.28.0`, `safetensors>=0.4.5`

### Frontend Dependencies (`frontend/package.json`)
- `react` (`^19.1.0`), `react-dom` (`^19.1.0`), `lucide-react` (`^0.511.0`), `vite` (`^6.3.5`), `@vitejs/plugin-react` (`^4.5.0`)

### Environment Configuration (`backend/.env`)
Copy `backend/.env.example` to `backend/.env` and set your PostgreSQL and JWT configuration:
```env
DB_HOST=localhost
DB_PORT=5433
DB_NAME=campuspulse
DB_USER=postgres
DB_PASSWORD=your_postgres_password
JWT_SECRET_KEY=change-this-to-a-secure-random-secret-key
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=720
CORS_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

---

## 8. Quick Start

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

---

## 9. API & Documentation References

- **Interactive Swagger UI**: `http://127.0.0.1:8000/docs`
- **Postman Collection**: [docs/CampusPulse_Postman_Collection.json](docs/CampusPulse_Postman_Collection.json)
- **Full Project Documentation PDF**: [docs/CampusPulse_Project_Documentation.pdf](docs/CampusPulse_Project_Documentation.pdf)
- **Pre-seeded Department & Admin Credentials**: `CREDENTIALS.txt` (kept locally, excluded from Git via `.gitignore`)
