# QueueLess — Smart Queue & Appointment Management

QueueLess is a full-stack queue and appointment platform for clinics, salons, service desks and other appointment-based businesses. Customers can book visits, join walk-in queues and track their place; staff can manage live service flow.

## Features
- Responsive Next.js dashboard with queue search and walk-in ticket creation
- FastAPI API backed by SQLAlchemy and persistent SQLite or PostgreSQL storage
- Live queue snapshots over WebSockets
- Staff administrator sign-in with expiring JWT sessions
- Staff-only ticket transitions: call, start, complete, skip and cancel
- FIFO wait estimates based on service duration
- Appointment creation and authenticated branch listing
- PostgreSQL schema, Docker Compose, API docs, tests and GitHub Actions CI

## Stack
- Frontend: Next.js 15, React 19, TypeScript
- Backend: FastAPI, SQLAlchemy 2, Pydantic
- Database: SQLite for local development; PostgreSQL in Docker Compose
- Authentication: environment-configured administrator credentials and signed JWT access tokens

## Run locally

### Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload --port 8000
```
The local SQLite database file is created automatically. API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
Open http://localhost:3000. The dashboard reads the branch queue from the API and subscribes to its WebSocket updates.

### Default local staff sign-in
The example environment uses:
- Email: `admin@queueless.local`
- Password: `ChangeThisLocalPassword!`

Change these values, `ADMIN_PASSWORD_SALT` and `JWT_SECRET` before sharing or deploying. Never commit your real environment file or secrets.

### Docker Compose
```bash
docker compose up --build
```
Compose starts PostgreSQL, the API and the frontend. Override the example administrator password, salt, JWT secret and database password through your shell environment or a private `.env` file before exposing the service.

## API
- `GET /health`
- `POST /api/auth/login` — returns an eight-hour JWT
- `GET /api/auth/me` — authenticated staff identity
- `GET /api/services`
- `POST /api/tickets` — public walk-in ticket creation
- `GET /api/queues/{branch_id}`
- `POST /api/tickets/{ticket_id}/transition` — staff JWT required
- `POST /api/appointments`
- `GET /api/appointments/{branch_id}` — staff JWT required
- `WS /ws/queues/{branch_id}`

## Important production hardening
The current authentication is a single environment-configured administrator account, not multi-user organization/branch RBAC. Before real customer use, add account provisioning, per-branch authorization and tenant isolation, login throttling, password reset/MFA, database migrations and backups, durable multi-worker WebSocket pub/sub, audit logs, rate limits, observability and privacy/retention controls. Rotate all example secrets. Do not expose staff operations without authentication.

## License
MIT
