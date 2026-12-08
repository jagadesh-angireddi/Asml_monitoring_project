
import csv

from equipment_monitoring.simulator import snapshot_manager
from equipment_monitoring.simulator import generator


def setup_simulator(tmp_path, monkeypatch, count=10):
    data_dir = tmp_path / "simulator"
    snapshot_dir = tmp_path / "snapshots"

    monkeypatch.setattr(generator, "DATA_DIR", data_dir)
    monkeypatch.setattr(snapshot_manager, "DATA_DIR", data_dir)
    monkeypatch.setattr(snapshot_manager, "SNAPSHOT_DIR", snapshot_dir)

    generator.initialize_machine_files()

    for _ in range(count):
        generator.generate_event("ETCH-001")

    return snapshot_dir


def test_create_snapshot(tmp_path, monkeypatch):
    setup_simulator(tmp_path, monkeypatch)

    result = snapshot_manager.create_snapshot("ETCH-001", 0, 5)

    assert result["start_cursor"] == 1
    assert result["end_cursor"] == 5
    assert result["row_count"] == 5


def test_snapshot_respects_500_row_limit(tmp_path, monkeypatch):
    setup_simulator(tmp_path, monkeypatch, count=510)

    result = snapshot_manager.create_snapshot("ETCH-001", 0)

    assert result["row_count"] == 500
    assert result["end_cursor"] == 500


def test_no_new_events_returns_none(tmp_path, monkeypatch):
    setup_simulator(tmp_path, monkeypatch, count=5)

    result = snapshot_manager.create_snapshot("ETCH-001", 5)

    assert result is None


def test_snapshot_is_immutable(tmp_path, monkeypatch):
    setup_simulator(tmp_path, monkeypatch, count=5)

    result = snapshot_manager.create_snapshot("ETCH-001", 0, 5)

    snapshot_path = (
        tmp_path / "snapshots" / "ETCH-001" / result["filename"]
    )

    original_content = snapshot_path.read_text()

    generator.generate_event("ETCH-001")

    assert snapshot_path.read_text() == original_content


def test_snapshot_metadata_matches_csv(tmp_path, monkeypatch):
    setup_simulator(tmp_path, monkeypatch, count=5)

    result = snapshot_manager.create_snapshot("ETCH-001", 0, 5)

    snapshot_path = snapshot_manager.get_snapshot_path(
        "ETCH-001", result["snapshot_id"]
    )

    with snapshot_path.open(newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == result["row_count"]
    assert int(rows[0]["cursor"]) == result["start_cursor"]
    assert int(rows[-1]["cursor"]) == result["end_cursor"]
