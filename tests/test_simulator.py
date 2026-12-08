
import csv

from equipment_monitoring.simulator import generator


def test_initialize_machine_files(tmp_path, monkeypatch):
    monkeypatch.setattr(generator, "DATA_DIR", tmp_path)

    generator.initialize_machine_files()

    assert (tmp_path / "ETCH-001.csv").exists()
    assert (tmp_path / "ETCH-002.csv").exists()


def test_generate_event_increments_cursor(tmp_path, monkeypatch):
    monkeypatch.setattr(generator, "DATA_DIR", tmp_path)

    generator.initialize_machine_files()

    generator.generate_event("ETCH-001")
    generator.generate_event("ETCH-001")

    file_path = tmp_path / "ETCH-001.csv"

    with file_path.open(newline="") as file:
        rows = list(csv.DictReader(file))

    assert len(rows) == 2
    assert rows[0]["cursor"] == "1"
    assert rows[1]["cursor"] == "2"
    assert all(row["machine_id"] == "ETCH-001" for row in rows)


def test_machines_have_independent_cursors(tmp_path, monkeypatch):
    monkeypatch.setattr(generator, "DATA_DIR", tmp_path)

    generator.initialize_machine_files()

    generator.generate_event("ETCH-001")
    generator.generate_event("ETCH-002")

    assert generator.get_next_cursor("ETCH-001") == 2
    assert generator.get_next_cursor("ETCH-002") == 2
