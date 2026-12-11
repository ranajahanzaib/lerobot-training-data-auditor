from __future__ import annotations

from enum import StrEnum
from pathlib import PurePosixPath

from pydantic import BaseModel, Field, field_validator


class SizeConfidence(StrEnum):
    EXACT = "EXACT"
    ESTIMATED = "ESTIMATED"
    PARTIAL = "PARTIAL"
    UNKNOWN = "UNKNOWN"


class AcquisitionFile(BaseModel):
    path: str
    size_bytes: int | None = None
    selected: bool = False
    required_by_episode_ids: list[int] = Field(default_factory=list)
    eligible_content_only: bool | None = None
    cached: bool = False

    @field_validator("path")
    @classmethod
    def safe_relative_path(cls, value: str) -> str:
        path = PurePosixPath(value)
        if (
            not value
            or value.startswith(("/", "\\"))
            or "\\" in value
            or ".." in path.parts
            or (len(value) > 1 and value[1] == ":")
        ):
            raise ValueError("Acquisition paths must be safe relative POSIX paths")
        return path.as_posix()


class AcquisitionPlan(BaseModel):
    selected_episode_ids: list[int] = Field(default_factory=list)
    required_files: list[AcquisitionFile] = Field(default_factory=list)
    logical_size_bytes: int | None = None
    physical_size_bytes: int | None = None
    transfer_size_bytes: int | None = None
    size_confidence: SizeConfidence = SizeConfidence.UNKNOWN
    blocked: bool = False
    blockers: list[str] = Field(default_factory=list)


def plan_files(
    files: list[AcquisitionFile], *, max_bytes: int | None = None, inventory_complete: bool = True
) -> AcquisitionPlan:
    """Plan physical files conservatively; missing sizes and uncertain contents block execution."""
    chosen_by_path: dict[str, list[AcquisitionFile]] = {}
    for item in files:
        if item.selected:
            chosen_by_path.setdefault(item.path, []).append(item)
    chosen: list[AcquisitionFile] = []
    for path, entries in sorted(chosen_by_path.items()):
        sizes = {entry.size_bytes for entry in entries}
        eligibilities = {entry.eligible_content_only for entry in entries}
        chosen.append(
            AcquisitionFile(
                path=path,
                size_bytes=next(iter(sizes)) if len(sizes) == 1 else None,
                selected=True,
                required_by_episode_ids=sorted(
                    {episode for entry in entries for episode in entry.required_by_episode_ids}
                ),
                eligible_content_only=next(iter(eligibilities))
                if len(eligibilities) == 1
                else None,
                cached=all(entry.cached for entry in entries),
            )
        )

    blockers = []
    if any(item.size_bytes is None or item.size_bytes < 0 for item in chosen):
        blockers.append("One or more required file sizes are unknown")
    if any(item.eligible_content_only is not True for item in chosen):
        blockers.append(
            "A required physical file is not verified to contain only eligible material"
        )
    physical = (
        None
        if any(item.size_bytes is None or item.size_bytes < 0 for item in chosen)
        else sum(item.size_bytes for item in chosen if item.size_bytes is not None)
    )
    transfer = (
        None
        if physical is None
        else sum(item.size_bytes or 0 for item in chosen if not item.cached)
    )
    if max_bytes is not None and physical is None:
        blockers.append("Cannot enforce the byte budget while required file sizes are unknown")
    elif max_bytes is not None and physical is not None and physical > max_bytes:
        blockers.append(f"Physical plan exceeds byte budget ({physical} > {max_bytes})")
    if any(
        "unknown" in blocker.lower() or "cannot enforce" in blocker.lower() for blocker in blockers
    ):
        confidence = SizeConfidence.UNKNOWN
    elif blockers or not inventory_complete:
        confidence = SizeConfidence.PARTIAL
    else:
        confidence = SizeConfidence.EXACT
    if not inventory_complete and confidence == SizeConfidence.EXACT:
        confidence = SizeConfidence.PARTIAL
    return AcquisitionPlan(
        selected_episode_ids=sorted(
            {episode for item in chosen for episode in item.required_by_episode_ids}
        ),
        required_files=chosen,
        physical_size_bytes=physical,
        transfer_size_bytes=transfer,
        size_confidence=confidence,
        blocked=bool(blockers),
        blockers=blockers,
    )
