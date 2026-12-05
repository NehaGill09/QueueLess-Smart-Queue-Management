# QueueLess — Smart Queue & Appointment Management

QueueLess is a full-stack queue and appointment platform for clinics, salons, service desks and other appointment-based businesses. Customers can join a walk-in queue or book an appointment; clinic teams manage service flow, staff access and daily activity.

## Features
- Responsive Next.js dashboard with live queue search, ticket creation and WebSocket updates
- Persistent SQLAlchemy storage using SQLite locally or PostgreSQL with Docker Compose
- Individual staff accounts with administrator and staff roles, password hashing and expiring JWT sessions
- Administrator-only staff provisioning, role assignment and account activation/deactivation
- Public appointment booking, staff appointment listing and booking status updates
- Daily analytics: ticket totals, completed/waiting/serving counts, appointment volume and service demand
- Branch QR code endpoint and mobile-friendly public customer check-in page
- Protected ticket transitions and public queue ticket creation
- API documentation, backend tests and GitHub Actions CI

## Stack
- Frontend: Next.js 15, React 19, TypeScript
- Backend: FastAPI, SQLAlchemy 2, Pydantic
- Database: SQLite for local development; PostgreSQL in Docker Compose
- Authentication: PBKDF2 password hashes and signed JWT access tokens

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
The local SQLite database and initial administrator are created automatically on first startup. API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
cp .env.example .env.local
npm install
npm run dev
```
Open http://localhost:3000. Staff sign in to access appointments, analytics and team management. The public check-in page is available at http://localhost:3000/check-in.

### Initial administrator
The default local environment seeds:
- Email: `admin@queueless.local`
- Password: `ChangeThisLocalPassword!`

Set `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_PASSWORD_SALT` and `JWT_SECRET` before first startup outside local development. The seed administrator is created only when its account is absent; changing environment values later does not automatically reset an existing password. Never commit real secrets.

### Docker Compose
```bash
docker compose up --build
```
Compose starts PostgreSQL, the API and the frontend. Configure `ADMIN_PASSWORD`, `ADMIN_PASSWORD_SALT`, `JWT_SECRET`, `POSTGRES_PASSWORD` and `FRONTEND_BASE_URL` through the shell or a private root `.env` file. For a hosted deployment, set `FRONTEND_BASE_URL` to the public frontend origin so the branch QR points to the correct site.

## API
- `GET /health`
- `POST /api/auth/login`, `GET /api/auth/me`
- `GET /api/services`
- `POST /api/tickets`, `GET /api/queues/{branch_id}`
- `POST /api/tickets/{ticket_id}/transition` — staff/admin
- `POST /api/appointments` — public booking
- `GET /api/appointments/{branch_id}`, `PATCH /api/appointments/{appointment_id}` — staff/admin
- `GET /api/analytics/{branch_id}` — staff/admin
- `GET /api/staff`, `POST /api/staff`, `PATCH /api/staff/{staff_id}/active` — administrator only
- `GET /api/branches/{branch_id}/qr` — SVG QR code
- `WS /ws/queues/{branch_id}`

## Production notes
This repository now has individual staff accounts and role checks, but is not yet a multi-tenant SaaS platform. Before handling real customer data, add branch-level authorization and tenant isolation, database migrations, login throttling, password reset/MFA, audit logs, durable multi-worker WebSocket pub/sub, backups, monitoring, privacy/retention controls and a production secret manager. Serve over HTTPS and rotate all example secrets. The QR destination must use the deployed frontend URL. No hosted deployment is configured by this repository change.

## License
MIT
