# Smart Library Reading Guide (Problem Statement #31)

**Domain:** Library Services  
Recommending books from cover photos, voice requests, library-skills videos, and catalogue records.

## Progress Roadmap

- [x] **Auth Service & Shared JWT Security** — Argon2 password hashing, short-lived access token + rotating refresh tokens, RBAC (`student`, `librarian`, `admin`), protected borrowing history, and seeded MongoDB catalogue (`services/auth-service/`, `services/common/`).
- [x] **Module 1: Existing AI with Multimodal Data** — FastAPI + Pydantic strict JSON endpoints for Text, Audio, Video, and Image using Google Gemini (`services/module1-multimodal/`).
- [ ] **Module 2: Custom Transformers** — Encoder-only (subject classification), Decoder-only (reading lists), Encoder-decoder (abstract summarization).
- [ ] **Module 3: Grounded RAG** — Multi-source ingestion, ChromaDB vector store, cited answers, ≥20 QA evaluation.
- [ ] **Module 4: Offline Open-Source Model + Fine-Tuning** — Local model + LoRA/QLoRA fine-tuning + librarian comparison report.
- [ ] **Frontend & Full Docker Microservices** — React + Vite UI, API gateway, `docker compose up -d`.

## Quick Start (Current Milestone: `m1-complete`)

1. Copy `.env.example` to `.env` and fill in `GEMINI_API_KEY`, `MONGO_URI`, and JWT secrets.
2. Create a Python 3.12 virtual environment and install requirements:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\pip.exe install -r services\auth-service\requirements.txt
   .\.venv\Scripts\pip.exe install -r services\module1-multimodal\requirements.txt
   ```
3. Seed MongoDB (`users`, `catalogue`, `borrowing_history`):
   ```powershell
   .\.venv\Scripts\python.exe services\auth-service\seed_db.py
   ```
4. Launch Auth & Module 1 services:
   ```powershell
   .\scripts\run_phase1.ps1
   ```
5. Open Swagger UIs:
   - Auth, JWT & Borrowing History: `http://127.0.0.1:8000/docs`
   - Module 1 (JWT-Protected Multimodal AI): `http://127.0.0.1:8001/docs`

### Demo Accounts (seeded by `seed_db.py`)
| Role | Email | Password |
| :--- | :--- | :--- |
| Student | `student@smartlibrary.edu` | `Student@123` |
| Librarian | `librarian@smartlibrary.edu` | `Librarian@123` |
| Admin | `admin@smartlibrary.edu` | `Admin@123` |

## Documentation
- [Module 1 Details](docs/module1.md)
