
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from equipment_monitoring.db.dependencies import get_db
from equipment_monitoring.models.task import Task
from equipment_monitoring.models.task_execution import TaskExecution
from equipment_monitoring.schemas.task import (
    TaskCreate,
    TaskResponse,
    TaskExecutionResponse,
)

router = APIRouter(
    prefix="/v1/tasks",
    tags=["Tasks"],
)


def ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)

    return dt.astimezone(timezone.utc)


@router.post(
    "",
    response_model=TaskResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_task(
    payload: TaskCreate,
    db: Session = Depends(get_db),
):
    task = Task(
        machine_id=payload.machine_id,
        start_at=payload.start_at,
        stop_at=payload.stop_at,
        interval_minutes=payload.interval_minutes,
        status="ACTIVE",
        last_processed_cursor=0,
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return task



@router.get(
    "",
    response_model=list[TaskResponse],
)
def get_tasks(
    db: Session = Depends(get_db),
):
    statement = (
    select(Task)
    .where(Task.status != "DELETED")
    .order_by(Task.id)
)

    return db.scalars(statement).all()


@router.get(
    "/{task_id}",
    response_model=TaskResponse,
)
def get_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task =  db.scalar(
    select(Task).where(
        Task.id == task_id,
        Task.status != "DELETED",
    )
)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    return task


@router.patch(
    "/{task_id}/pause",
    response_model=TaskResponse,
)
def pause_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    if task.status in {"DELETED", "COMPLETED"}:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot pause a {task.status.lower()} task",
        )

    if task.status == "ACTIVE":
        task.status = "PAUSED"
        db.commit()
        db.refresh(task)

    return task

@router.patch(
    "/{task_id}/resume",
    response_model=TaskResponse,
)
def resume_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None or task.status == "DELETED":
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    if task.status == "COMPLETED":
        raise HTTPException(
            status_code=409,
            detail="Cannot resume a completed task",
        )

    if task.status == "PAUSED":
        now = datetime.now(timezone.utc)

        stop_at = task.stop_at

        # SQLite may return a naive datetime.
        if stop_at.tzinfo is None:
            stop_at = stop_at.replace(tzinfo=timezone.utc)
        else:
            stop_at = stop_at.astimezone(timezone.utc)

        if now >= stop_at:
            task.status = "COMPLETED"
        else:
            task.status = "ACTIVE"

        db.commit()
        db.refresh(task)

    return task

@router.delete(
    "/{task_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def delete_task(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    # Soft delete: preserve task and execution history.
    task.status = "DELETED"

    db.commit()

    return Response(status_code=204)


@router.get(
    "/{task_id}/executions",
    response_model=list[TaskExecutionResponse],
)
def get_task_executions(
    task_id: int,
    db: Session = Depends(get_db),
):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found",
        )

    statement = (
        select(TaskExecution)
        .where(TaskExecution.task_id == task_id)
        .order_by(
            TaskExecution.started_at.desc(),
            TaskExecution.id.desc(),
        )
    )

    return db.scalars(statement).all()
