
from datetime import datetime, timezone

from equipment_monitoring.models.event import Event


def create_event(
    db,
    machine_id,
    cursor,
    event_code,
    severity,
    timestamp,
):
    event = Event(
        machine_id=machine_id,
        cursor=cursor,
        event_code=event_code,
        severity=severity,
        timestamp=timestamp,
    )
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


def test_get_all_events(client, test_session_factory):
    db = test_session_factory()

    try:
        create_event(
            db, "ETCH-001", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-001", 2, "PRESSURE_LOW", "WARNING",
            datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-002", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    response = client.get("/v1/events")

    assert response.status_code == 200

    data = response.json()

    assert data["total_count"] == 3
    assert len(data["events"]) == 3

    # Newest timestamp first
    assert data["events"][0]["machine_id"] == "ETCH-002"


def test_filter_events_by_machine(client, test_session_factory):
    db = test_session_factory()

    try:
        create_event(
            db, "ETCH-001", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-002", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    response = client.get(
        "/v1/events",
        params={"machine_id": "ETCH-001"},
    )

    assert response.status_code == 200
    assert response.json()["total_count"] == 1
    assert response.json()["events"][0]["machine_id"] == "ETCH-001"


def test_filter_events_by_code_and_severity(client, test_session_factory):
    db = test_session_factory()

    try:
        create_event(
            db, "ETCH-001", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-001", 2, "PRESSURE_LOW", "WARNING",
            datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    response = client.get(
        "/v1/events",
        params={
            "event_code": " temp_high ",
            "severity": "critical",
        },
    )

    assert response.status_code == 200
    assert response.json()["total_count"] == 1
    assert response.json()["events"][0]["event_code"] == "TEMP_HIGH"


def test_timestamp_range_is_inclusive(client, test_session_factory):
    db = test_session_factory()

    try:
        create_event(
            db, "ETCH-001", 1, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 10, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-001", 2, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 11, 0, tzinfo=timezone.utc),
        )
        create_event(
            db, "ETCH-001", 3, "TEMP_HIGH", "CRITICAL",
            datetime(2026, 12, 8, 12, 0, tzinfo=timezone.utc),
        )
    finally:
        db.close()

    response = client.get(
        "/v1/events",
        params={
            "start_time": "2026-12-08T10:00:00Z",
            "end_time": "2026-12-08T11:00:00Z",
        },
    )

    assert response.status_code == 200
    assert response.json()["total_count"] == 2


def test_pagination_preserves_total_count(client, test_session_factory):
    db = test_session_factory()

    try:
        for cursor in range(1, 4):
            create_event(
                db,
                "ETCH-001",
                cursor,
                "TEMP_HIGH",
                "CRITICAL",
                datetime(
                    2026, 12, 8, 10, cursor,
                    tzinfo=timezone.utc,
                ),
            )
    finally:
        db.close()

    response = client.get(
        "/v1/events",
        params={"page": 1, "page_size": 2},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_count"] == 3
    assert data["page"] == 1
    assert data["page_size"] == 2
    assert len(data["events"]) == 2


def test_invalid_severity_returns_422(client):
    response = client.get(
        "/v1/events",
        params={"severity": "UNKNOWN"},
    )

    assert response.status_code == 422


def test_invalid_pagination_returns_422(client):
    response = client.get(
        "/v1/events",
        params={"page": 0},
    )

    assert response.status_code == 422
