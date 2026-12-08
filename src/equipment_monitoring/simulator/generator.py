
import csv
import random
import time
from datetime import datetime, timezone
from pathlib import Path

DATA_DIR = Path("data/simulator")

MACHINES = ["ETCH-001", "ETCH-002"]

EVENT_CODES = [
    "TEMP_HIGH",
    "PRESSURE_LOW",
    "VIBRATION_HIGH",
    "MACHINE_STARTED",
    "MACHINE_STOPPED",
]

HEADERS = ["cursor", "timestamp", "event_code", "machine_id"]


def initialize_machine_files():
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    for machine_id in MACHINES:
        file_path = DATA_DIR / f"{machine_id}.csv"

        if not file_path.exists():
            with file_path.open("w", newline="") as file:
                writer = csv.writer(file)
                writer.writerow(HEADERS)


def get_next_cursor(machine_id: str) -> int:
    file_path = DATA_DIR / f"{machine_id}.csv"

    with file_path.open("r", newline="") as file:
        rows = list(csv.DictReader(file))

    if not rows:
        return 1

    return int(rows[-1]["cursor"]) + 1


def generate_event(machine_id: str):
    file_path = DATA_DIR / f"{machine_id}.csv"

    cursor = get_next_cursor(machine_id)

    event = {
        "cursor": cursor,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event_code": random.choice(EVENT_CODES),
        "machine_id": machine_id,
    }

    with file_path.open("a", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=HEADERS)
        writer.writerow(event)

    print(f"Generated: {machine_id} | Cursor: {cursor}")


def run_simulator():
    initialize_machine_files()

    print("Machine simulator started...")

    while True:
        for machine_id in MACHINES:
            generate_event(machine_id)

        time.sleep(2)


if __name__ == "__main__":
    run_simulator()
