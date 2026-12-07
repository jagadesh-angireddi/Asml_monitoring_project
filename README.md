# Scheduled Equipment Event Monitoring API

A backend application built with **Python, FastAPI, SQLAlchemy, and PostgreSQL** to monitor equipment events, register important event codes, and manage scheduled monitoring tasks.

The application is being developed as part of a backend engineering take-home assignment.

## 1. Project Overview

The objective is to build a backend service that periodically retrieves event data from simulated machines, identifies important events based on operator-registered event codes, stores matching events, and exposes them through REST APIs.

The system is designed around three main database entities:

- **Event Code Rules:** Stores the event codes that operators want to monitor.
- **Tasks:** Stores monitoring schedules for individual machines.
- **Events:** Stores important machine events identified during processing.
- **Task Executions:** Maintains the execution history of scheduled tasks.

## 2. Technology Stack

| Technology | Purpose |
|---|---|
| Python 3.13 | Backend programming language |
| FastAPI | REST API framework |
| SQLAlchemy 2.x | ORM and database operations |
| PostgreSQL | Relational database |
| Alembic | Database migrations |
| Pydantic v2 | Request validation and response schemas |
| Docker | PostgreSQL container |
| Pytest | Automated testing (planned) |
| Celery | Background task processing (planned) |
| Redis | Celery message broker (planned) |

## 3. Project Structure

```text
equipment-monitoring-api/
│
├── alembic/
│   ├── versions/
│   └── env.py
│
├── data/
│   └── snapshots/
│
├── src/
│   └── equipment_monitoring/
│       ├── __init__.py
│       ├── main.py
│       │
│       ├── api/
│       │   └── routes/
│       │       ├── event_codes.py
│       │       └── tasks.py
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
│       │   ├── __init__.py
│       │   ├── event_code.py
│       │   ├── task.py
│       │   ├── event.py
│       │   └── task_execution.py
│       │
│       ├── schemas/
│       │   ├── event_code.py
│       │   └── task.py
│       │
│       ├── services/
│       ├── simulator/
│       └── workers/
│
├── tests/
├── compose.yaml
├── alembic.ini
├── pyproject.toml
├── uv.lock
├── .env.example
├── .gitignore
└── README.md
```

The simulator, worker, and service modules are reserved for upcoming implementation.

## 4. Architecture

The application follows a layered architecture.

### API Layer

Contains FastAPI route handlers responsible for accepting HTTP requests, validating input, calling database operations, and returning responses.

### Schema Layer

Uses Pydantic models to validate incoming requests and serialize database objects into API responses.

### Model Layer

Contains SQLAlchemy ORM models that define the database structure.

### Database Layer

Manages the SQLAlchemy engine, database sessions, and FastAPI database dependencies.

### Migration Layer

Alembic manages database schema changes and keeps database structure synchronized with SQLAlchemy models.

## 5. Database Design

The application currently defines four SQLAlchemy models.

### EventCodeRule

Stores event codes registered by operators.

Fields:

- `id`
- `event_code`
- `event_description`
- `severity`
- `is_active`
- `created_at`

Supported severity values:

- INFO
- WARNING
- CRITICAL

Event codes are normalized by trimming whitespace and converting them to uppercase.

Only one active rule can exist for a particular event code. Deleting a rule deactivates it rather than physically removing it, allowing historical data to be retained and the code to be registered again.

### Task

Stores monitoring schedules for machines.

Fields:

- `id`
- `machine_id`
- `status`
- `start_at`
- `stop_at`
- `interval_minutes`
- `last_processed_cursor`
- `created_at`

Supported task statuses:

- ACTIVE
- PAUSED
- COMPLETED
- DELETED

The cursor represents the last successfully processed event for a machine.

### Event

Stores important machine events that match active event-code rules.

Fields:

- `id`
- `machine_id`
- `cursor`
- `timestamp`
- `event_code`
- `severity`

Event identity is enforced using a unique constraint on `(machine_id, cursor)` to prevent duplicate event storage.

Severity is stored with the event when it is processed, preserving the historical severity even if the event-code rule changes later.

### TaskExecution

Stores the execution history of monitoring tasks.

Fields:

- `id`
- `task_id`
- `status`
- `started_at`
- `finished_at`
- `file_name`
- `start_cursor`
- `end_cursor`
- `downloaded_count`
- `matched_count`
- `error_message`

Supported execution statuses:

- RUNNING
- SUCCESS
- FAILED
- SKIPPED

Each execution belongs to a task through a foreign-key relationship.

## 6. API Endpoints

The following APIs have been implemented.

### Event Code Rules API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/event-codes` | Register an event code |
| GET | `/v1/event-codes` | Retrieve active event codes |
| DELETE | `/v1/event-codes/{event_code}` | Deactivate an event code |

Example request:

```json
{
    "event_code": "TEMP_HIGH",
    "event_description": "Temperature above limit",
    "severity": "CRITICAL"
}
```

Expected behavior:

- Event codes are normalized to uppercase.
- Invalid severity values are rejected.
- Duplicate active event codes return HTTP 409.
- Successful registration returns HTTP 201.
- Deletion performs a soft delete and returns HTTP 204.
- Inactive event codes are excluded from the listing.
- An inactive code can be registered again.

### Task Scheduling API

| Method | Endpoint | Description |
|---|---|---|
| POST | `/v1/tasks` | Create a monitoring task |
| GET | `/v1/tasks` | Retrieve all tasks |
| GET | `/v1/tasks/{task_id}` | Retrieve a specific task |
| PATCH | `/v1/tasks/{task_id}/pause` | Pause a task |
| PATCH | `/v1/tasks/{task_id}/resume` | Resume a task |
| DELETE | `/v1/tasks/{task_id}` | Soft-delete a task |
| GET | `/v1/tasks/{task_id}/executions` | Retrieve task execution history |

Example request:

```json
{
    "machine_id": "ETCH-001",
    "start_at": "2026-12-08T08:00:00Z",
    "stop_at": "2026-12-09T08:00:00Z",
    "interval_minutes": 5
}
```

Validation includes:

- Machine ID cannot be empty.
- Start and stop timestamps must include timezone information.
- Stop time must be later than start time.
- Interval must be a positive integer.
- Missing task IDs return HTTP 404.
- Deleted and completed tasks cannot be resumed.

Task deletion is implemented as a soft delete to preserve execution history.

**Note:** Task creation and lifecycle management are implemented. Actual periodic scheduling and background dispatch are pending Celery integration.

## 7. Database Configuration

PostgreSQL runs in Docker using Docker Compose.

Example `.env` configuration:

```env
APP_NAME=Equipment Monitoring API
APP_ENV=development
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/equipment_monitoring
```

Never commit the actual `.env` file. Use `.env.example` to provide configuration placeholders.

### Database Connection

SQLAlchemy creates the database engine using the configured database URL.

A session factory is used to create database sessions, and FastAPI's `get_db` dependency manages session creation and cleanup for API requests.

## 8. Setup and Installation

### Prerequisites

- Python 3.13
- uv package manager
- Docker Desktop
- Git

### Clone the repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd equipment-monitoring-api
```

### Create and activate the virtual environment

```bash
uv sync
```

For Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### Configure environment variables

Create a `.env` file in the project root using the values shown in the Database Configuration section.

### Start PostgreSQL

```bash
docker compose up -d db
```

Check the running container:

```bash
docker compose ps
```

### Apply database migrations

```bash
uv run alembic upgrade head
```

This creates the database tables from the Alembic migration.

### Start the FastAPI application

```bash
uv run uvicorn equipment_monitoring.main:app --reload --app-dir src
```

The application will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

## 9. Database Migrations

Alembic is used to manage database schema changes.

Generate a migration after modifying SQLAlchemy models:

```bash
uv run alembic revision --autogenerate -m "describe schema change"
```

Apply migrations:

```bash
uv run alembic upgrade head
```

Check the current migration version:

```bash
uv run alembic current
```

Migration files are maintained in the `alembic/versions/` directory and should be committed to version control.

## 10. Current Implementation Status

### Completed

- [x] Project structure and environment setup
- [x] FastAPI application initialization
- [x] PostgreSQL Docker container
- [x] SQLAlchemy engine and session management
- [x] Four SQLAlchemy models
- [x] Alembic initialization and initial migration
- [x] Event Code Rules API implementation
- [x] Task Scheduling API implementation

### Pending

- [ ] Machine simulator and continuous event generation
- [ ] CSV snapshot generation and download endpoints
- [ ] Celery and Redis configuration
- [ ] Celery Beat scheduling
- [ ] Background event processing
- [ ] Cursor advancement and failure recovery
- [ ] Idempotent event persistence
- [ ] Processed Events API
- [ ] Automated Pytest coverage
- [ ] Complete Docker Compose application
- [ ] Final end-to-end testing

## 11. Design Decisions and Trade-offs

### PostgreSQL

PostgreSQL was selected as the relational database because it provides transaction support, constraints, indexing, and reliable data persistence.

### SQLAlchemy

SQLAlchemy 2.x provides ORM-based database operations and keeps database access separate from API route logic.

### Alembic

Alembic provides version-controlled database migrations instead of relying on manually creating or modifying tables.

### Soft Deletion

Event-code rules and tasks are deactivated rather than physically deleted. This preserves historical records and execution history.

### Cursor-Based Processing

The cursor is maintained per task and represents the last successfully processed machine event. The planned worker will use this value to request only newer events from the simulator.


