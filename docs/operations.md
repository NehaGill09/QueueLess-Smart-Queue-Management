# Operations and API guide

## Queue lifecycle
- `waiting`: customer has joined the line.
- `called`: staff has called the customer.
- `serving`: service has started; one active serving ticket per branch is enforced by the demo store.
- `completed`: service finished.
- `skipped` / `cancelled`: ticket leaves the active queue.

Allowed staff transitions:
| Action | From | To |
|---|---|---|
| call | waiting | called |
| start | called | serving |
| complete | serving | completed |
| skip | waiting | skipped |
| cancel | waiting | cancelled |

## Endpoints
| Method | Path | Purpose |
|---|---|---|
| GET | /health | Health and persistence mode |
| GET | /api/services | Service catalogue |
| POST | /api/tickets | Join walk-in queue |
| GET | /api/queues/{branch_id} | Queue snapshot |
| POST | /api/tickets/{ticket_id}/transition | Staff workflow action |
| POST | /api/appointments | Book appointment |
| GET | /api/appointments/{branch_id} | List branch appointments |
| WS | /ws/queues/{branch_id} | Queue snapshot and updates |

Use `backend/tests/test_api.py` for request lifecycle examples. API request/response details are also available from FastAPI's interactive docs at `/docs`.
