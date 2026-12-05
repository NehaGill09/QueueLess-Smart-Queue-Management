# QueueLess — Smart Queue & Appointment Management

QueueLess is a full-stack queue and appointment platform for clinics, salons, service desks and other appointment-based businesses. Customers can book visits, join walk-in queues and track their place; staff can manage live service flow.

## Features
- Interactive customer and staff queue dashboard with local demo data
- FastAPI service catalogue, walk-in ticket creation and queue snapshots
- Staff ticket lifecycle: call, start, complete, skip and cancel
- FIFO wait-time estimates based on service duration
- Branch-scoped WebSocket snapshots and update events
- Appointment creation and branch listing API
- PostgreSQL reference schema with organization, branch, staff, service, ticket and appointment tables
- Docker Compose, environment examples, API docs, automated tests and CI

## Architecture
- `frontend/`: Next.js 15, React 19, TypeScript dashboard (currently demo/local-state mode)
- `backend/`: FastAPI API with process-local demo repository
- `database/schema.sql`: PostgreSQL reference schema and indexes

The frontend dashboard currently runs with local demo data. The backend API runs independently and can be explored through its interactive Swagger docs. The API's in-memory store resets on restart and is not shared between workers. The SQL schema documents the intended durable data model; a PostgreSQL repository and authentication layer remain required before real multi-user production use.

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
Open http://localhost:3000.

### Docker
Run `docker compose up --build`. The backend uses the documented demo store; PostgreSQL is not started by the current compose file.

## API
- `GET /health`
- `GET /api/services`
- `POST /api/tickets`
- `GET /api/queues/{branch_id}`
- `POST /api/tickets/{ticket_id}/transition`
- `POST /api/appointments`
- `GET /api/appointments/{branch_id}`
- `WS /ws/queues/{branch_id}`

See `docs/architecture.md` and `docs/operations.md`.

## Production hardening still required
Implement a PostgreSQL-backed transactional repository, database-generated ticket numbering, authentication and role/branch authorization, tenant isolation, durable notifications, multi-worker WebSocket pub/sub, rate limiting, observability, backups and privacy/retention policies. Never expose staff operations publicly without authorization.

## Security
Do not commit secrets. Configure credentials through environment variables or a deployment secret manager. The demo mode does not require API keys.

## License
MIT
