
def create_event_code(client, event_code="TEMP_HIGH",
                      severity="CRITICAL"):
    return client.post(
        "/v1/event-codes",
        json={
            "event_code": event_code,
            "event_description": "Temperature is above threshold",
            "severity": severity,
        },
    )


def test_create_event_code(client):
    response = create_event_code(
        client,
        event_code=" temp_high ",
        severity="critical",
    )

    assert response.status_code == 201

    data = response.json()

    assert data["event_code"] == "TEMP_HIGH"
    assert data["severity"] == "CRITICAL"
    assert data["is_active"] is True


def test_duplicate_active_event_code_returns_409(client):
    first = create_event_code(client)
    second = create_event_code(client)

    assert first.status_code == 201
    assert second.status_code == 409


def test_list_only_active_event_codes(client):
    first = create_event_code(client, "TEMP_HIGH")
    second = create_event_code(client, "PRESSURE_LOW")

    assert first.status_code == 201
    assert second.status_code == 201

    delete_response = client.delete(
        "/v1/event-codes/TEMP_HIGH"
    )

    assert delete_response.status_code == 204

    response = client.get("/v1/event-codes")

    assert response.status_code == 200

    codes = [item["event_code"] for item in response.json()]

    assert "TEMP_HIGH" not in codes
    assert "PRESSURE_LOW" in codes


def test_delete_event_code(client):
    create_response = create_event_code(client)

    assert create_response.status_code == 201

    response = client.delete(
        "/v1/event-codes/TEMP_HIGH"
    )

    assert response.status_code == 204

    # Deleted rule should no longer appear in active rules
    list_response = client.get("/v1/event-codes")

    codes = [
        item["event_code"]
        for item in list_response.json()
    ]

    assert "TEMP_HIGH" not in codes


def test_reregister_deleted_event_code(client):
    first = create_event_code(client)

    assert first.status_code == 201

    delete_response = client.delete(
        "/v1/event-codes/TEMP_HIGH"
    )

    assert delete_response.status_code == 204

    # Registering the same code again should be allowed
    second = create_event_code(client)

    assert second.status_code == 201
    assert second.json()["event_code"] == "TEMP_HIGH"
