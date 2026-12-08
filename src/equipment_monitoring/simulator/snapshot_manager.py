
import csv
import json
import uuid
from pathlib import Path

DATA_DIR = Path("data/simulator")
SNAPSHOT_DIR = Path("data/snapshots")

MAX_SNAPSHOT_ROWS = 500

HEADERS = ["cursor", "timestamp", "event_code", "machine_id"]


def create_snapshot(
    machine_id: str,
    last_cursor: int,
    limit: int = MAX_SNAPSHOT_ROWS,
):
    if machine_id not in {"ETCH-001", "ETCH-002"}:
        raise ValueError("Unknown machine")

    if last_cursor < 0:
        raise ValueError("last_cursor cannot be negative")

    if not 1 <= limit <= MAX_SNAPSHOT_ROWS:
        raise ValueError("limit must be between 1 and 500")

    source_file = DATA_DIR / f"{machine_id}.csv"

    if not source_file.exists():
        raise FileNotFoundError(f"No event data for {machine_id}")

    new_events = []

    with source_file.open("r", newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        for row in reader:
            if int(row["cursor"]) > last_cursor:
                new_events.append(row)

            if len(new_events) == limit:
                break

    if not new_events:
        return None

    snapshot_id = str(uuid.uuid4())

    machine_snapshot_dir = SNAPSHOT_DIR / machine_id
    machine_snapshot_dir.mkdir(parents=True, exist_ok=True)

    filename = f"{snapshot_id}.csv"
    snapshot_path = machine_snapshot_dir / filename

    # "x" creates a new file and refuses to overwrite an existing one.
    with snapshot_path.open("x", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(new_events)

    metadata = {
        "snapshot_id": snapshot_id,
        "machine_id": machine_id,
        "filename": filename,
        "start_cursor": int(new_events[0]["cursor"]),
        "end_cursor": int(new_events[-1]["cursor"]),
        "row_count": len(new_events),
    }

    metadata_path = machine_snapshot_dir / f"{snapshot_id}.json"

    with metadata_path.open("x", encoding="utf-8") as file:
        json.dump(metadata, file, indent=4)

    return metadata


def list_snapshots(machine_id: str):
    machine_snapshot_dir = SNAPSHOT_DIR / machine_id

    if not machine_snapshot_dir.exists():
        return []

    snapshots = []

    for metadata_file in machine_snapshot_dir.glob("*.json"):
        with metadata_file.open("r", encoding="utf-8") as file:
            snapshots.append(json.load(file))

    return sorted(snapshots, key=lambda item: item["start_cursor"])


def get_snapshot(machine_id: str, snapshot_id: str):
    if machine_id not in {"ETCH-001", "ETCH-002"}:
        return None

    metadata_path = (
        SNAPSHOT_DIR / machine_id / f"{snapshot_id}.json"
    )

    if not metadata_path.exists():
        return None

    with metadata_path.open("r", encoding="utf-8") as file:
        return json.load(file)


def get_snapshot_path(machine_id: str, snapshot_id: str):
    metadata = get_snapshot(machine_id, snapshot_id)

    if metadata is None:
        return None

    return SNAPSHOT_DIR / machine_id / metadata["filename"]
