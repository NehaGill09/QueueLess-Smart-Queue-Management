# Architecture

## Request flow
1. Customer chooses a branch and service in the web client.
2. The API validates the service and creates a ticket.
3. Queue state is recalculated in FIFO order using each service's configured duration.
4. Staff transition tickets through waiting → called → serving → completed (or skipped/cancelled).
5. WebSocket clients receive a branch-scoped queue snapshot after mutations.

## Domain boundaries
- Organization owns branches.
- Branch owns services, staff memberships, appointments and queue tickets.
- Service duration drives baseline wait-time estimates.
- Staff roles are owner, admin and staff; production authorization must enforce role and branch scope server-side.

## Current implementation
The API uses a thread-safe, process-local in-memory store for an immediately runnable demo. WebSocket connections are held in-process. This is intentionally not a durable or horizontally scalable persistence layer. `database/schema.sql` documents the PostgreSQL relational model and important constraints, including one active serving ticket per branch.

## Production evolution
Introduce repository interfaces and SQLAlchemy transactions, database-backed ticket counters, authentication middleware, tenant isolation, an outbox for event delivery, Redis pub/sub for multi-worker WebSockets, audit logs and idempotency keys. Never trust a branch ID or role supplied by an unauthenticated client.
