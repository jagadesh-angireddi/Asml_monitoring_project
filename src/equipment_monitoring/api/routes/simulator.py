
from uuid import UUID

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse, Response

from equipment_monitoring.simulator.snapshot_manager import (
    create_snapshot,
    get_snapshot,
    get_snapshot_path,
    list_snapshots,
)

router = APIRouter(
    prefix="/v1/machines",
    tags=["Machine Simulator"],
)

VALID_MACHINES = {"ETCH-001", "ETCH-002"}


def validate_machine(machine_id: str):
    if machine_id not in VALID_MACHINES:
        raise HTTPException(
            status_code=404,
            detail="Machine not found",
        )


@router.post("/{machine_id}/snapshots")
def create_machine_snapshot(
    machine_id: str,
    last_cursor: int = Query(ge=0),
    limit: int = Query(default=500, ge=1, le=500),
):
    validate_machine(machine_id)

    metadata = create_snapshot(
        machine_id=machine_id,
        last_cursor=last_cursor,
        limit=limit,
    )

    if metadata is None:
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return metadata


@router.get("/{machine_id}/snapshots")
def get_machine_snapshots(machine_id: str):
    validate_machine(machine_id)
    return list_snapshots(machine_id)


@router.get("/{machine_id}/snapshots/{snapshot_id}")
def get_machine_snapshot_metadata(
    machine_id: str,
    snapshot_id: str,
):
    validate_machine(machine_id)

    try:
        UUID(snapshot_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    metadata = get_snapshot(machine_id, snapshot_id)

    if metadata is None:
        raise HTTPException(
            status_code=404,
            detail="Snapshot not found",
        )

    return metadata


@router.get("/{machine_id}/snapshots/{snapshot_id}/download")
def download_machine_snapshot(
    machine_id: str,
    snapshot_id: str,
):
    validate_machine(machine_id)

    try:
        UUID(snapshot_id)
    except ValueError:
        raise HTTPException(status_code=404, detail="Snapshot not found")

    metadata = get_snapshot(machine_id, snapshot_id)
    file_path = get_snapshot_path(machine_id, snapshot_id)

    if metadata is None or file_path is None or not file_path.is_file():
        raise HTTPException(
            status_code=404,
            detail="Snapshot file not found",
        )

    return FileResponse(
        path=file_path,
        media_type="text/csv",
        filename=metadata["filename"],
    )
