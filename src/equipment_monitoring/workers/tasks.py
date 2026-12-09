
from datetime import datetime, timezone
from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from equipment_monitoring.db.session import SessionLocal
from equipment_monitoring.models.event import Event
from equipment_monitoring.models.event_code import EventCodeRule
from equipment_monitoring.models.task import Task
from equipment_monitoring.models.task_execution import TaskExecution
from equipment_monitoring.services.simulator_client import (
    SimulatorClientError,
    fetch_snapshot,
)
from equipment_monitoring.workers.celery_app import celery_app


def utc_now():
    return datetime.now(timezone.utc)


@celery_app.task(name="equipment_monitoring.test_task")
def test_task():
    return {
        "status": "success",
        "message": "Celery worker executed the task successfully",
    }


@celery_app.task(
    bind=True,
    name="equipment_monitoring.process_task",
    autoretry_for=(SimulatorClientError,),
    retry_kwargs={"max_retries": 3},
    retry_backoff=True,
)
def process_equipment_task(self, task_id: int):
    db = SessionLocal()
    execution_id = None

    try:
        task = db.get(Task, task_id)

        if task is None:
            return {"status": "NOT_FOUND", "task_id": task_id}

        execution = TaskExecution(
            task_id=task_id,
            status="RUNNING",
            started_at=utc_now(),
        )

        db.add(execution)
        db.flush()
        


        execution_id = execution.id
        db.commit()
        # Lock the task row so duplicate workers cannot
        # process the same cursor simultaneously.
        with db.begin():
            task = db.scalar(
                select(Task)
                .where(Task.id == task_id)
                .with_for_update()
            )

            execution = db.get(TaskExecution, execution_id)

            if task is None or task.status != "ACTIVE":
                execution.status = "SKIPPED"
                execution.finished_at = utc_now()

                return {
                    "status": "SKIPPED",
                    "reason": "Task is not active",
                }

            stop_at = task.stop_at

            if stop_at.tzinfo is None:
                stop_at = stop_at.replace(tzinfo=timezone.utc)
            else:
                stop_at = stop_at.astimezone(timezone.utc)

            if utc_now() >= stop_at:
                task.status = "COMPLETED"
                execution.status = "SKIPPED"
                execution.finished_at = utc_now()

                return {
                    "status": "SKIPPED",
                    "reason": "Task has reached its stop time",
                }

            last_cursor = task.last_processed_cursor

            snapshot = fetch_snapshot(
                machine_id=task.machine_id,
                last_cursor=last_cursor,
            )

            if snapshot is None:
                execution.status = "SKIPPED"
                execution.finished_at = utc_now()

                return {
                    "status": "SKIPPED",
                    "reason": "No new events",
                }

            metadata, rows = snapshot

            active_rules = db.scalars(
                select(EventCodeRule).where(
                    EventCodeRule.is_active.is_(True)
                )
            ).all()

            severity_by_code = {
                rule.event_code: rule.severity
                for rule in active_rules
            }

            stored_count = 0

            for row in rows:
                event_code = row["event_code"].strip().upper()

                # Only registered active event codes are stored.
                if event_code not in severity_by_code:
                    continue

                event = Event(
                    machine_id=row["machine_id"],
                    cursor=int(row["cursor"]),
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    event_code=event_code,
                    severity=severity_by_code[event_code],
                )

                # A unique constraint protects against duplicate
                # machine/cursor events, even across task deliveries.
                try:
                    with db.begin_nested():
                        db.add(event)
                        db.flush()
                    stored_count += 1
                except IntegrityError:
                    # The event already exists. Continue processing.
                    pass

            # Advance over ALL downloaded rows, including
            # rows whose event codes were not registered.
            task.last_processed_cursor = metadata["end_cursor"]

            execution.status = "SUCCESS"
            execution.finished_at = utc_now()
            execution.file_name = metadata["filename"]
            execution.start_cursor = metadata["start_cursor"]
            execution.end_cursor = metadata["end_cursor"]
            execution.downloaded_count = len(rows)
            execution.matched_count = stored_count

        # Events, cursor and successful execution are committed
        # together when the transaction above exits.

        return {
            "status": "SUCCESS",
            "task_id": task_id,
            "downloaded_count": len(rows),
            "matched_count": stored_count,
            "end_cursor": metadata["end_cursor"],
        }

    except Exception as exc:
        db.rollback()

        # Record failure separately. The processing transaction
        # has rolled back, so the cursor remains unchanged.
        if execution_id is not None:
            failed_execution = db.get(TaskExecution, execution_id)

            if (
                failed_execution is not None
                and failed_execution.status == "RUNNING"
            ):
                failed_execution.status = "FAILED"
                failed_execution.finished_at = utc_now()
                failed_execution.error_message = str(exc)[:2000]
                db.commit()

        raise

    finally:
        db.close()


@celery_app.task(name="equipment_monitoring.dispatch_due_tasks")
def dispatch_due_tasks():
    db = SessionLocal()
    now = utc_now()
    due_task_ids = []

    try:
        with db.begin():
            tasks = db.scalars(
                select(Task)
                .where(Task.status == "ACTIVE")
                .with_for_update()
            ).all()

            for task in tasks:
                if now >= task.stop_at:
                    task.status = "COMPLETED"
                    continue

                if now < task.start_at:
                    continue

                # Avoid dispatching while an execution is running.
                running_execution = db.scalar(
                    select(TaskExecution.id).where(
                        TaskExecution.task_id == task.id,
                        TaskExecution.status == "RUNNING",
                    ).limit(1)
                )

                if running_execution:
                    continue

                interval_seconds = task.interval_minutes * 60

                elapsed_seconds = (
                    now - task.start_at
                ).total_seconds()

                slot_number = int(
                    elapsed_seconds // interval_seconds
                )

                scheduled_for = task.start_at + timedelta(
                    seconds=slot_number * interval_seconds
                )

                if scheduled_for >= task.stop_at:
                    task.status = "COMPLETED"
                    continue

                if (
                    task.last_scheduled_at is None
                    or scheduled_for > task.last_scheduled_at
                ):
                    task.last_scheduled_at = scheduled_for
                    due_task_ids.append(task.id)

        # Publish only after committing the scheduled timestamp.
        for task_id in due_task_ids:
            process_equipment_task.delay(task_id)

        return {
            "dispatched_count": len(due_task_ids),
            "task_ids": due_task_ids,
        }

    finally:
        db.close()
