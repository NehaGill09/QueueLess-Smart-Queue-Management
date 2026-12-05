# QueueLess — Smart Queue & Appointment Management

QueueLess is a full-stack queue and appointment platform for clinics, salons, service desks and other appointment-based businesses. Customers can book visits, join walk-in queues and track their place; staff can manage live service flow.

## Features
- Customer-facing service catalogue, appointment booking and walk-in ticket creation
- Live queue board with estimated wait times and ticket status
- Staff operations: call next, start service, complete, skip and cancel
- Branch-aware service and queue model
- FastAPI REST API plus WebSocket event stream
- PostgreSQL-ready SQL schema with tenant/branch-aware relationships
- Responsive Next.js dashboard with interactive demo mode
- Docker Compose, environment examples, API docs and CI workflow

## Architecture
- `frontend/`: Next.js 15, React 19, TypeScript
- `backend/`: FastAPI, Pydantic, SQLAlchemy 2, PostgreSQL
- `database/schema.sql`: relational schema and indexes

The API currently uses an in-memory repository so the application can be explored without credentials. The SQL schema and database dependency establish the persistence path; wire a production repository before deploying multi-instance workloads.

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

API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```

Open http://localhost:3000. The frontend includes a demo queue experience; set `NEXT_PUBLIC_API_URL=http://localhost:8000` to connect to the API.

### Docker
Copy `backend/.env.example` to `backend/.env`, then run `docker compose up --build`.

## API overview
- `GET /health`
- `GET /api/services`
- `POST /api/tickets` — create a walk-in ticket
- `GET /api/queues/{branch_id}` — queue snapshot
- `POST /api/tickets/{ticket_id}/transition` — staff workflow
- `POST /api/appointments` and `GET /api/appointments/{branch_id}`
- `WS /ws/queues/{branch_id}` — queue change events

See `docs/architecture.md` and `docs/operations.md` for design notes.

## Important production work
The included in-memory repository is process-local and resets on restart. Before real customer use, implement and test a PostgreSQL-backed repository, authentication/authorization, tenant isolation, durable notifications, rate limiting, observability, backups and privacy/retention policies. Never expose staff operations publicly.

## Security
Do not commit secrets. Configure credentials through environment variables or your deployment provider's secret manager. The demo mode does not require API keys.

## License
MIT
