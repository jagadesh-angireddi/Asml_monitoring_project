
import csv
from io import StringIO

import httpx

from equipment_monitoring.core.config import settings


class SimulatorClientError(Exception):
    pass


def fetch_snapshot(
    machine_id: str,
    last_cursor: int,
    limit: int = 500,
):
    base_url = settings.SIMULATOR_BASE_URL.rstrip("/")

    try:
        with httpx.Client(timeout=30.0) as client:
            response = client.post(
                f"{base_url}/v1/machines/{machine_id}/snapshots",
                params={
                    "last_cursor": last_cursor,
                    "limit": limit,
                },
            )

            if response.status_code == 204:
                return None

            response.raise_for_status()
            metadata = response.json()

            download_response = client.get(
                f"{base_url}/v1/machines/{machine_id}/snapshots/"
                f"{metadata['snapshot_id']}/download"
            )
            download_response.raise_for_status()

    except (httpx.HTTPError, KeyError, ValueError) as exc:
        raise SimulatorClientError(str(exc)) from exc

    rows = list(csv.DictReader(StringIO(download_response.text)))

    cursors = [int(row["cursor"]) for row in rows]

    if (
        not rows
        or len(rows) > limit
        or len(rows) != metadata["row_count"]
        or metadata["machine_id"] != machine_id
        or cursors[0] != metadata["start_cursor"]
        or cursors[-1] != metadata["end_cursor"]
        or cursors[0] <= last_cursor
        or any(current <= previous for previous, current in zip(cursors, cursors[1:]))
        or any(row["machine_id"] != machine_id for row in rows)
    ):
        raise SimulatorClientError("Invalid simulator snapshot")

    return metadata, rows
