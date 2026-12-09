# Scheduled Equipment Event Monitoring API

A backend application built with **FastAPI, PostgreSQL, SQLAlchemy, Celery, Redis, and Docker Compose** to monitor equipment events, identify configured event codes, and maintain scheduled monitoring tasks with execution history.

## 1. Project Overview

The application continuously generates equipment events for multiple machines and provides an API to configure and monitor scheduled event-processing tasks.

Each monitoring task:

- Monitors a specific machine.
- Runs at a configured interval.
- Downloads event snapshots from the simulator.
- Identifies events matching active event-code rules.
- Stores matching events in PostgreSQL.
- Tracks processing progress using machine-specific cursors.
- Maintains execution history, including success and failure details.

The system supports multiple machines, including `ETCH-001` and `ETCH-002`.

## 2. Tech Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Backend development |
| FastAPI | REST API |
| PostgreSQL | Persistent database |
| SQLAlchemy 2.x | ORM and database operations |
| Alembic | Database migrations |
| Celery | Background task processing |
| Redis | Celery message broker and result backend |
| Pydantic | Request validation and response schemas |
| Pytest | Automated testing |
| Docker | Containerization |
| Docker Compose | Multi-service orchestration |

## 3. Architecture

```text
                  Equipment Event Simulator
                            |
                            v
                   Generated CSV Events
                            |
                            v
                    FastAPI Application
                            |
             +--------------+--------------+
             |                             |
             v                             v
       Event Code Rules              Monitoring Tasks
             |                             |
             +--------------+--------------+
                            |
                            v
                    PostgreSQL
                            ^
                            |
                      Celery Worker
                            ^
                            |
                       Redis Broker
                            ^
                            |
                     Celery Beat
                            |
                            v
                  Due Task Dispatcher
                            |
                            v
                   Simulator Snapshot API
                            |
                            v
                   Event Processing
                            |
                            v
                 Store Matching Events
                   and Update Cursor
```

### Main Components

**FastAPI**
- Exposes REST endpoints.
- Manages event-code rules and monitoring tasks.
- Provides event querying and simulator snapshot endpoints.

**Equipment Simulator**
- Continuously generates events for multiple machines.
- Maintains an independent cursor for each machine.
- Generates CSV snapshots containing up to 500 records.

**Celery Beat**
- Periodically checks for monitoring tasks that are due.
- Dispatches eligible tasks to Celery workers.

**Celery Worker**
- Downloads simulator snapshots.
- Validates and processes events.
- Filters events using active event-code rules.
- Stores matching events and updates the task cursor.

**PostgreSQL**
- Stores monitoring tasks, event-code rules, matching events, and execution history.

**Redis**
- Acts as the Celery message broker and result backend.

## 4. Project Structure

```text
equipment-monitoring-api/
│
├── alembic/
│   └── versions/
│
├── data/
│   ├── simulator/
│   └── snapshots/
│
├── src/
│   └── equipment_monitoring/
│       ├── api/
│       │   └── routes/
│       │       ├── event_codes.py
│       │       ├── tasks.py
│       │       ├── events.py
│       │       └── simulator.py
│       │
│       ├── core/
│       │   └── config.py
│       │
│       ├── db/
│       │   ├── base.py
│       │   ├── session.py
│       │   └── dependencies.py
│       │
│       ├── models/
│       │   ├── event.py
│       │   ├── event_code.py
│       │   ├── task.py
│       │   └── task_execution.py
│       │
│       ├── schemas/
│       │
│       ├── services/
│       │   └── simulator_client.py
│       │
│       ├── simulator/
│       │   ├── generator.py
│       │   └── snapshot_manager.py
│       │
│       ├── workers/
│       │   ├── celery_app.py
│       │   └── tasks.py
│       │
│       └── main.py
│
├── tests/
│   ├── conftest.py
│   ├── test_event_codes.py
│   ├── test_tasks.py
│   ├── test_events.py
│   ├── test_simulator.py
│   ├── test_snapshots.py
│   └── test_worker.py
│
├── .env
├── .env.example
├── .gitignore
├── alembic.ini
├── compose.yaml
├── Dockerfile
├── pyproject.toml
├── uv.lock
└── README.md
```

## 5. Configuration

Create a `.env` file in the project root.

```env
APP_NAME=Equipment Monitoring API
APP_ENV=development

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/equipment_monitoring

REDIS_URL=redis://localhost:6379/0

SIMULATOR_BASE_URL=http://127.0.0.1:8000
```

For Docker Compose, the services use their internal service names:

- PostgreSQL: `db`
- Redis: `redis`
- API: `api`

The Compose configuration overrides the local connection URLs accordingly.

**Note:** Do not commit your actual `.env` file or production credentials.

## 6. Running Locally

### Prerequisites

- Python 3.13
- uv
- PostgreSQL
- Redis

### Step 1: Clone the repository

```bash
git clone <your-repository-url>
cd equipment-monitoring-api
```

### Step 2: Install dependencies

```bash
uv sync
```

### Step 3: Configure environment variables

Create the `.env` file using the configuration shown above.

### Step 4: Run database migrations

```bash
uv run alembic upgrade head
```

### Step 5: Start the simulator

```bash
uv run python -m equipment_monitoring.simulator.generator
```

### Step 6: Start FastAPI

```bash
uv run uvicorn equipment_monitoring.main:app --reload --app-dir src
```

API documentation:

```text
http://localhost:8000/docs
```

### Step 7: Start the Celery worker

```bash
uv run celery -A equipment_monitoring.workers.celery_app:celery_app worker --loglevel=info --pool=solo
```

### Step 8: Start Celery Beat

```bash
uv run celery -A equipment_monitoring.workers.celery_app:celery_app beat --loglevel=info
```
## 7. Running with Docker Compose

The application uses Docker Compose to orchestrate six services:

| Service | Description |
|---|---|
| `db` | PostgreSQL database |
| `redis` | Celery message broker and result backend |
| `api` | FastAPI application |
| `worker` | Executes background event-processing tasks |
| `beat` | Periodically dispatches due monitoring tasks |
| `simulator` | Continuously generates equipment events |

### Architecture

```text
                    Docker Compose
                          |
        +-----------------+------------------+
        |                 |                  |
        v                 v                  v
   PostgreSQL           Redis              FastAPI
      (db)             (broker)             (api)
        ^                 ^                  |
        |                 |                  |
        |             +---+---+              |
        |             |       |              |
        |             v       v              v
        |           Worker   Beat       Simulator API
        |             |       |              ^
        +-------------+-------+              |
                                             |
                                      Shared Volume
                                      simulator_data
                                             |
                                             v
                                         Simulator
```

### Build Docker images

```bash
docker compose build
```

### Start all services

```bash
docker compose up -d
```

The API container automatically runs database migrations before starting the FastAPI server.

### Verify running containers

```bash
docker compose ps
```

### Access API documentation

Once the API container is running:

http://localhost:8000/docs

### View logs

View logs from all services:

```bash
docker compose logs -f
```

View individual service logs:

```bash
docker compose logs -f api
docker compose logs -f worker
docker compose logs -f beat
docker compose logs -f simulator
docker compose logs -f db
docker compose logs -f redis
```

### Stop services

```bash
docker compose down
```

### Stop services and remove volumes

```bash
docker compose down -v
```

**Warning:** Removing volumes deletes persisted PostgreSQL data and simulator data.

### Docker volumes

| Volume | Purpose |
|---|---|
| `postgres_data` | Persists PostgreSQL database files |
| `simulator_data` | Shares simulator event files and snapshots between the API and simulator containers |

### Internal service communication

Docker Compose provides internal DNS resolution between services.

| Service | Internal address |
|---|---|
| PostgreSQL | `db:5432` |
| Redis | `redis:6379` |
| FastAPI | `api:8000` |

The worker communicates with the simulator through the FastAPI snapshot endpoints using `http://api:8000`.


## 8. API Endpoints

All application endpoints use the `/v1` prefix.

### Event Code Management

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/event-codes` | Register an event-code rule |
| GET | `/v1/event-codes` | List active event-code rules |
| DELETE | `/v1/event-codes/{event_code}` | Deactivate an event-code rule |

Supported severity levels:

- `INFO`
- `WARNING`
- `CRITICAL`

Event codes are normalized to uppercase. Deleted rules are soft-deactivated, preserving historical records.

### Monitoring Tasks

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/tasks` | Create a monitoring task |
| GET | `/v1/tasks` | List monitoring tasks |
| GET | `/v1/tasks/{task_id}` | Retrieve a task |
| PATCH | `/v1/tasks/{task_id}/pause` | Pause a task |
| PATCH | `/v1/tasks/{task_id}/resume` | Resume a task |
| DELETE | `/v1/tasks/{task_id}` | Soft-delete a task |
| GET | `/v1/tasks/{task_id}/executions` | Retrieve execution history |

Task statuses:

- `ACTIVE`
- `PAUSED`
- `COMPLETED`
- `DELETED`

### Events

| Method | Endpoint | Description |
|---|---|---|
| GET | `/v1/events` | Retrieve matching events |

Supported query filters:

- `machine_id`
- `event_code`
- `severity`
- `start_time`
- `end_time`
- `page`
- `page_size`

Events are ordered by timestamp descending, followed by event ID descending.

### Simulator

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/machines/{machine_id}/snapshots` | Create a CSV snapshot |
| GET | `/v1/machines/{machine_id}/snapshots` | List snapshots |
| GET | `/v1/machines/{machine_id}/snapshots/{snapshot_id}` | Retrieve snapshot metadata |
| GET | `/v1/machines/{machine_id}/snapshots/{snapshot_id}/download` | Download snapshot CSV |

A snapshot contains at most 500 records. If no new records are available, the API returns HTTP 204.

## 9. Event Processing Workflow

1. A monitoring task is created with a machine ID, start time, stop time, and interval.
2. Celery Beat periodically checks for due tasks.
3. Eligible task IDs are dispatched to Celery workers through Redis.
4. The worker retrieves the task's last processed cursor.
5. The worker requests a simulator snapshot using the machine ID and cursor.
6. The worker validates the downloaded CSV.
7. Events are filtered using currently active event-code rules.
8. Matching events are stored in PostgreSQL with their configured severity.
9. The task cursor advances to the snapshot's `end_cursor` only after successful processing.
10. Execution history is updated with processing status and statistics.

### Cursor Management

Each machine maintains an independent, monotonically increasing cursor.

For example:

```text
ETCH-001: 1, 2, 3, 4, 5, ...
ETCH-002: 1, 2, 3, 4, 5, ...
```

The cursor ensures that previously processed records are not repeatedly processed.

### Duplicate Processing Protection

The database enforces a unique constraint on:

```text
(machine_id, cursor)
```

This prevents duplicate event records when a task is delivered more than once.

Matching events and cursor advancement are performed within the same database transaction so that a failed processing operation does not advance the cursor.

### Execution History

Each execution records:

- Execution status
- Start and finish timestamps
- Snapshot filename
- Start and end cursor
- Number of downloaded records
- Number of matching events stored
- Error details, if processing fails

Supported execution statuses:

- `RUNNING`
- `SUCCESS`
- `FAILED`
- `SKIPPED`

## 10. Database Migrations

Alembic is used to manage database schema changes.

Generate a migration:

```bash
uv run alembic revision --autogenerate -m "migration description"
```

Apply migrations:

```bash
uv run alembic upgrade head
```

Check the current migration:

```bash
uv run alembic current
```

## 11. Running Tests

Install development dependencies:

```bash
uv sync
```

Run all tests:

```bash
uv run pytest -v
```

Run an individual test module:

```bash
uv run pytest tests/test_worker.py -v
```

The test suite uses an isolated SQLite in-memory database and mocks simulator interactions where appropriate.

Test coverage includes:

- Event-code registration, normalization, duplicate handling, and soft deletion.
- Monitoring task creation, validation, pause, resume, and deletion.
- Event filtering, sorting, and pagination.
- Simulator event generation and snapshot creation.
- Worker processing, event matching, cursor advancement, and duplicate protection.
- Worker failure handling and execution history.

## 12. Design Decisions

### PostgreSQL

PostgreSQL provides persistent relational storage, transaction support, unique constraints, and reliable data consistency.

### SQLAlchemy

SQLAlchemy 2.x provides ORM-based database access and transaction management.

### Celery and Redis

Celery separates background processing from HTTP request handling. Redis provides the broker used to dispatch tasks to workers.

### Cursor-Based Processing

Machine-specific cursors provide incremental event processing without repeatedly downloading previously processed records.

### Soft Deletion

Monitoring tasks and event-code rules are deactivated rather than physically removed, preserving historical information.

### Transactional Processing

Matching events and cursor advancement are committed together to avoid advancing the cursor when event persistence fails.

## 13. Future Improvements

- Add authentication and role-based access control.
- Add structured logging and monitoring.
- Improve task-dispatch reliability and concurrency handling.
- Add integration tests covering the complete Docker Compose environment.
- Add production deployment configuration and observability.

## 14. AI Assistance Disclosure

AI tools were used as development assistance for understanding requirements, exploring implementation approaches, debugging, and preparing documentation. The implementation, testing, and final review were carried out as part of the project development process.
