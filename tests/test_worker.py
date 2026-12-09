
from datetime import datetime, timedelta, timezone

import pytest

from equipment_monitoring.models.task import Task
from equipment_monitoring.models.event import Event
from equipment_monitoring.models.event_code import EventCodeRule
from equipment_monitoring.models.task_execution import TaskExecution
from equipment_monitoring.services.simulator_client import SimulatorClientError
from equipment_monitoring.workers import tasks as worker_tasks


def create_task(db, status="ACTIVE"):
    now = datetime.now(timezone.utc)

    task = Task(
        machine_id="ETCH-001",
        status=status,
        start_at=now - timedelta(hours=1),
        stop_at=now + timedelta(hours=2),
        interval_minutes=5,
        last_processed_cursor=0,
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return task.id


def create_rule(db, event_code, severity, is_active=True):
    rule = EventCodeRule(
        event_code=event_code,
        event_description=f"Test rule for {event_code}",
        severity=severity,
        is_active=is_active,
    )

    db.add(rule)
    db.commit()
    return rule


@pytest.fixture
def worker_environment(test_session_factory, monkeypatch):
    # Make the worker use our isolated SQLite database.
    monkeypatch.setattr(
        worker_tasks,
        "SessionLocal",
        test_session_factory,
    )

    return test_session_factory


def sample_snapshot():
    return {
        "filename": "snapshot_test.csv",
        "start_cursor": 1,
        "end_cursor": 3,
        "row_count": 3,
    }, [
        {
            "machine_id": "ETCH-001",
            "cursor": "1",
            "timestamp": "2026-12-09T10:00:00+00:00",
            "event_code": "TEMP_HIGH",
        },
        {
            "machine_id": "ETCH-001",
            "cursor": "2",
            "timestamp": "2026-12-09T10:01:00+00:00",
            "event_code": "PRESSURE_LOW",
        },
        {
            "machine_id": "ETCH-001",
            "cursor": "3",
            "timestamp": "2026-12-09T10:02:00+00:00",
            "event_code": "UNKNOWN_EVENT",
        },
    ]


def test_worker_successful_processing(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db)

    create_rule(db, "TEMP_HIGH", "CRITICAL")
    create_rule(db, "PRESSURE_LOW", "WARNING", is_active=False)

    db.close()

    metadata, rows = sample_snapshot()

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        lambda **kwargs: (metadata, rows),
    )

    result = worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    task = db.get(Task, task_id)
    events = db.query(Event).all()
    executions = db.query(TaskExecution).all()

    assert result["status"] == "SUCCESS"
    assert result["downloaded_count"] == 3
    assert result["matched_count"] == 1
    assert result["end_cursor"] == 3

    assert task.last_processed_cursor == 3

    assert len(events) == 1
    assert events[0].event_code == "TEMP_HIGH"
    assert events[0].severity == "CRITICAL"

    assert len(executions) == 1
    assert executions[0].status == "SUCCESS"
    assert executions[0].downloaded_count == 3
    assert executions[0].matched_count == 1

    db.close()


def test_worker_skips_when_no_new_events(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db)
    db.close()

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        lambda **kwargs: None,
    )

    result = worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    task = db.get(Task, task_id)
    execution = db.query(TaskExecution).one()

    assert result["status"] == "SKIPPED"
    assert task.last_processed_cursor == 0
    assert execution.status == "SKIPPED"

    db.close()


def test_worker_skips_inactive_task(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db, status="PAUSED")
    db.close()

    def unexpected_snapshot(**kwargs):
        pytest.fail("Snapshot should not be requested for a paused task")

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        unexpected_snapshot,
    )

    result = worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    execution = db.query(TaskExecution).one()

    assert result["status"] == "SKIPPED"
    assert execution.status == "SKIPPED"

    db.close()


def test_worker_duplicate_delivery_does_not_duplicate_events(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db)

    create_rule(db, "TEMP_HIGH", "CRITICAL")
    db.close()

    metadata, rows = sample_snapshot()

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        lambda **kwargs: (metadata, rows),
    )

    # First delivery
    first_result = worker_tasks.process_equipment_task.run(task_id)

    # Simulate duplicate delivery of the same snapshot
    second_result = worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    events = db.query(Event).all()
    executions = db.query(TaskExecution).all()
    task = db.get(Task, task_id)

    assert first_result["status"] == "SUCCESS"
    assert second_result["status"] == "SUCCESS"

    # Only one matching event should exist.
    assert len(events) == 1

    # Both deliveries should have execution records.
    assert len(executions) == 2

    # Cursor must remain at the snapshot end cursor.
    assert task.last_processed_cursor == 3

    db.close()


def test_worker_failure_does_not_advance_cursor(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db)

    create_rule(db, "TEMP_HIGH", "CRITICAL")
    db.close()

    metadata, rows = sample_snapshot()

    # Invalid timestamp causes processing to fail.
    rows[0]["timestamp"] = "invalid-timestamp"

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        lambda **kwargs: (metadata, rows),
    )

    with pytest.raises(ValueError):
        worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    task = db.get(Task, task_id)
    events = db.query(Event).all()
    execution = db.query(TaskExecution).one()

    assert task.last_processed_cursor == 0
    assert len(events) == 0
    assert execution.status == "FAILED"
    assert execution.error_message is not None

    db.close()


def test_worker_simulator_failure_does_not_advance_cursor(
    worker_environment,
    monkeypatch,
):
    db = worker_environment()
    task_id = create_task(db)
    db.close()

    def raise_simulator_error(**kwargs):
        raise SimulatorClientError("Simulator unavailable")

    monkeypatch.setattr(
        worker_tasks,
        "fetch_snapshot",
        raise_simulator_error,
    )

    with pytest.raises(SimulatorClientError):
        worker_tasks.process_equipment_task.run(task_id)

    db = worker_environment()

    task = db.get(Task, task_id)
    execution = db.query(TaskExecution).one()

    assert task.last_processed_cursor == 0
    assert execution.status == "FAILED"
    assert "Simulator unavailable" in execution.error_message

    db.close()
