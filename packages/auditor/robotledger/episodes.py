from __future__ import annotations

import json
from pathlib import Path
from string import Formatter
from typing import Any

from pydantic import BaseModel, Field

from .models import ProvenanceStatus

MAX_METADATA_BYTES = 64 * 1024 * 1024


class EpisodeRecord(BaseModel):
    episode_index: int
    length_frames: int | None = None
    tasks: list[str] = Field(default_factory=list)
    source_id: str | None = None
    data_file: str | None = None
    video_files: list[str] = Field(default_factory=list)
    frame_start: int | None = None
    frame_end: int | None = None
    raw: dict[str, Any] = Field(default_factory=dict)


class FormatInspection(BaseModel):
    format_name: str
    version: str | None = None
    supported_for_episode_mapping: bool = False
    episode_count: int | None = None
    frame_count: int | None = None
    fps: float | None = None
    robot_type: str | None = None
    task_count: int | None = None
    episodes: list[EpisodeRecord] = Field(default_factory=list)
    provenance_status: ProvenanceStatus = ProvenanceStatus.UNKNOWN
    issues: list[str] = Field(default_factory=list)


def _read_json(path: Path) -> dict[str, Any]:
    if path.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError(
            f"Metadata file exceeds {MAX_METADATA_BYTES} byte safety limit: {path.name}"
        )
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise TypeError(f"Expected a JSON object in {path}")
    return value


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if path.stat().st_size > MAX_METADATA_BYTES:
        raise ValueError(
            f"Metadata file exceeds {MAX_METADATA_BYTES} byte safety limit: {path.name}"
        )
    rows = []
    with path.open(encoding="utf-8") as stream:
        for number, line in enumerate(stream, 1):
            if line.strip():
                value = json.loads(line)
                if not isinstance(value, dict):
                    raise ValueError(f"JSONL row {number} is not an object")
                rows.append(value)
    return rows


def _render_path(template: Any, values: dict[str, Any]) -> str | None:
    if not isinstance(template, str):
        return None
    try:
        for _, field_name, _, _ in Formatter().parse(template):
            if field_name and values.get(field_name) is None:
                return None
        rendered = template.format(**values)
    except (KeyError, ValueError, IndexError):
        return None
    normalized = Path(rendered)
    if (
        "\\" in rendered
        or (len(rendered) > 1 and rendered[1] == ":")
        or normalized.is_absolute()
        or ".." in normalized.parts
    ):
        return None
    return normalized.as_posix()


def inspect_dataset(root: Path) -> FormatInspection:
    """Inspect local metadata only; never import or execute dataset-provided code."""
    root = root.resolve(strict=True)
    info_path = root / "meta" / "info.json"
    if not info_path.is_file():
        return FormatInspection(format_name="UNKNOWN", issues=["meta/info.json was not found"])
    info = _read_json(info_path)
    version = str(info.get("codebase_version") or info.get("version") or "") or None
    if version and version.lstrip("v").startswith("2"):
        format_name = "LeRobot v2"
    elif version and version.lstrip("v").startswith("3"):
        format_name = "LeRobot v3"
    else:
        format_name = "LeRobot-compatible / unknown version"
    result = FormatInspection(
        format_name=format_name,
        version=version,
        supported_for_episode_mapping=bool(version and version.lstrip("v").startswith("2")),
        episode_count=info.get("total_episodes"),
        frame_count=info.get("total_frames"),
        fps=info.get("fps"),
        robot_type=info.get("robot_type"),
        task_count=info.get("total_tasks"),
    )
    jsonl = root / "meta" / "episodes.jsonl"
    if jsonl.is_file():
        rows = _read_jsonl(jsonl)
        episodes = []
        for row in rows:
            idx = row.get("episode_index")
            if not isinstance(idx, int):
                result.issues.append("Episode row without integer episode_index was skipped")
                continue
            data_path = row.get("data_file") or _render_path(
                info.get("data_path"),
                {
                    "episode_index": idx,
                    "episode_chunk": idx // info["chunks_size"]
                    if isinstance(info.get("chunks_size"), int) and info["chunks_size"] > 0
                    else None,
                },
            )
            video_paths = row.get("video_files") if isinstance(row.get("video_files"), list) else []
            if not video_paths and isinstance(info.get("features"), dict):
                for feature_name in info["features"]:
                    if feature_name.startswith("observation.images."):
                        path = _render_path(
                            info.get("video_path"),
                            {
                                "video_key": feature_name,
                                "episode_index": idx,
                                "episode_chunk": idx // info["chunks_size"]
                                if isinstance(info.get("chunks_size"), int)
                                and info["chunks_size"] > 0
                                else None,
                            },
                        )
                        if path:
                            video_paths.append(path)
            episodes.append(
                EpisodeRecord(
                    episode_index=idx,
                    length_frames=row.get("length") or row.get("length_frames"),
                    tasks=row.get("tasks") if isinstance(row.get("tasks"), list) else [],
                    source_id=row.get("source_id") or row.get("dataset_id"),
                    data_file=data_path,
                    video_files=video_paths,
                    frame_start=row.get("from_index") or row.get("frame_start"),
                    frame_end=row.get("to_index") or row.get("frame_end") or row.get("length"),
                    raw=row,
                )
            )
        result.episodes = episodes
        result.episode_count = (
            result.episode_count if result.episode_count is not None else len(episodes)
        )
        if (
            len(episodes) == result.episode_count
            and episodes
            and all(ep.source_id for ep in episodes)
        ):
            result.provenance_status = ProvenanceStatus.COMPLETE
        else:
            result.provenance_status = (
                ProvenanceStatus.PARTIAL if episodes else ProvenanceStatus.UNKNOWN
            )
            result.issues.append(
                "Episode records do not prove original-source mapping for every episode"
            )
        result.supported_for_episode_mapping = True
    elif format_name == "LeRobot v3":
        episode_dir = root / "meta" / "episodes"
        parquet_files = sorted(episode_dir.glob("*.parquet")) if episode_dir.is_dir() else []
        if not parquet_files:
            result.issues.append("v3 chunked episode Parquet metadata was not found")
        else:
            try:
                import pyarrow.parquet as pq
            except ImportError:
                result.issues.append(
                    "Install the parquet extra to inspect v3 episode Parquet metadata"
                )
            else:
                for parquet_path in parquet_files:
                    parquet_file = pq.ParquetFile(parquet_path)
                    for batch in parquet_file.iter_batches(batch_size=20_000):
                        for row in batch.to_pylist():
                            idx = row.get("episode_index")
                            if not isinstance(idx, int):
                                result.issues.append(
                                    "v3 episode record without integer episode_index was skipped"
                                )
                                continue
                            data_meta = row.get("data") if isinstance(row.get("data"), dict) else {}
                            data_path = _render_path(info.get("data_path"), data_meta)
                            video_paths = []
                            video_meta = (
                                row.get("videos") if isinstance(row.get("videos"), dict) else {}
                            )
                            video_template = info.get("video_path")
                            for camera, values in video_meta.items():
                                if isinstance(values, dict):
                                    path = _render_path(
                                        video_template, {**values, "video_key": camera}
                                    )
                                    if path:
                                        video_paths.append(path)
                            result.episodes.append(
                                EpisodeRecord(
                                    episode_index=idx,
                                    length_frames=row.get("length"),
                                    tasks=row.get("tasks")
                                    if isinstance(row.get("tasks"), list)
                                    else [],
                                    source_id=row.get("source_id") or row.get("dataset_id"),
                                    data_file=data_path,
                                    video_files=video_paths,
                                    frame_start=data_meta.get("from"),
                                    frame_end=data_meta.get("to"),
                                    raw=row,
                                )
                            )
                result.episode_count = (
                    result.episode_count
                    if result.episode_count is not None
                    else len(result.episodes)
                )
                result.supported_for_episode_mapping = True
                if (
                    len(result.episodes) == result.episode_count
                    and result.episodes
                    and all(ep.source_id for ep in result.episodes)
                ):
                    result.provenance_status = ProvenanceStatus.COMPLETE
                else:
                    result.provenance_status = (
                        ProvenanceStatus.PARTIAL if result.episodes else ProvenanceStatus.UNKNOWN
                    )
                    result.issues.append(
                        "v3 metadata does not establish original-source mapping for every episode"
                    )
    else:
        result.issues.append("No supported episode metadata file was found")
    return result


def compress_indices(indices: list[int]) -> list[tuple[int, int]]:
    """Compress unique integer IDs into inclusive, deterministic ranges."""
    values = sorted(set(indices))
    if not values:
        return []
    ranges = []
    start = previous = values[0]
    for value in values[1:]:
        if value == previous + 1:
            previous = value
            continue
        ranges.append((start, previous))
        start = previous = value
    ranges.append((start, previous))
    return ranges
