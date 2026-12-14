# Setup Guide

## Prerequisites

- Python 3.11 or newer
- Node.js and npm
- PostgreSQL for production
- Npcap or equivalent capture support for the sniffer on Windows

## Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

Backend Swagger: `http://127.0.0.1:8000/api/docs`

## Frontend

```powershell
cd frontend
npm ci
npm run dev
```

Frontend: `http://127.0.0.1:5173`

Set `VITE_API_BASE_URL` to the backend API URL if it is not hosted at `/api`.

## Standalone website

Open `index.html` directly, or serve the repository root with any static server.

## Network sniffer

```powershell
python "code alpa/network_sniffer.py" --count 20 --output packet_logs.csv
```

Use only on networks and systems you are authorized to monitor.
