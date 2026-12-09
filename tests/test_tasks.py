
from datetime import datetime, timedelta, timezone


def create_task(client):
    now = datetime.now(timezone.utc)

    return client.post(
        "/v1/tasks",
        json={
            "machine_id": "ETCH-001",
            "start_at": now.isoformat(),
            "stop_at": (now + timedelta(hours=2)).isoformat(),
            "interval_minutes": 5,
        },
    )


def test_create_task(client):
    response = create_task(client)

    assert response.status_code == 201

    data = response.json()

    assert data["machine_id"] == "ETCH-001"
    assert data["status"] == "ACTIVE"
    assert data["interval_minutes"] == 5


def test_reject_invalid_interval(client):
    now = datetime.now(timezone.utc)

    response = client.post(
        "/v1/tasks",
        json={
            "machine_id": "ETCH-001",
            "start_at": now.isoformat(),
            "stop_at": (now + timedelta(hours=2)).isoformat(),
            "interval_minutes": 0,
        },
    )

    assert response.status_code == 422


def test_reject_invalid_time_range(client):
    now = datetime.now(timezone.utc)

    response = client.post(
        "/v1/tasks",
        json={
            "machine_id": "ETCH-001",
            "start_at": (now + timedelta(hours=2)).isoformat(),
            "stop_at": now.isoformat(),
            "interval_minutes": 5,
        },
    )

    assert response.status_code == 422


def test_list_tasks(client):
    create_task(client)

    response = client.get("/v1/tasks")

    assert response.status_code == 200
    assert len(response.json()) >= 1


def test_get_task(client):
    create_response = create_task(client)
    task_id = create_response.json()["task_id"]

    response = client.get(f"/v1/tasks/{task_id}")

    assert response.status_code == 200
    assert response.json()["task_id"] == task_id


def test_pause_and_resume_task(client):
    create_response = create_task(client)
    task_id = create_response.json()["task_id"]

    pause_response = client.patch(
        f"/v1/tasks/{task_id}/pause"
    )

    assert pause_response.status_code == 200
    assert pause_response.json()["status"] == "PAUSED"

    resume_response = client.patch(
        f"/v1/tasks/{task_id}/resume"
    )

    assert resume_response.status_code == 200
    assert resume_response.json()["status"] == "ACTIVE"


def test_delete_task(client):
    create_response = create_task(client)
    task_id = create_response.json()["task_id"]

    response = client.delete(f"/v1/tasks/{task_id}")

    assert response.status_code == 204

    get_response = client.get(f"/v1/tasks/{task_id}")

    assert get_response.status_code == 404


def test_get_task_execution_history(client):
    create_response = create_task(client)
    task_id = create_response.json()["task_id"]

    response = client.get(
        f"/v1/tasks/{task_id}/executions"
    )

    assert response.status_code == 200
    assert response.json() == []
