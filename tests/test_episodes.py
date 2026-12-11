import json

from robotledger.episodes import compress_indices, inspect_dataset
from robotledger.models import ProvenanceStatus


def test_lerobot_v2_metadata_is_not_lineage_without_source_ids(tmp_path):
    meta = tmp_path / "meta"
    meta.mkdir()
    (meta / "info.json").write_text(
        json.dumps(
            {
                "codebase_version": "v2.1",
                "total_episodes": 2,
                "total_frames": 8,
                "fps": 10,
                "robot_type": "so100",
            }
        )
    )
    (meta / "episodes.jsonl").write_text(
        '{"episode_index":0,"length":4}\n{"episode_index":1,"length":4}\n'
    )
    result = inspect_dataset(tmp_path)
    assert result.format_name == "LeRobot v2"
    assert result.episode_count == 2
    assert result.provenance_status == ProvenanceStatus.PARTIAL


def test_unknown_format_does_not_guess(tmp_path):
    assert inspect_dataset(tmp_path).format_name == "UNKNOWN"


def test_ranges_are_stable_and_inclusive():
    assert compress_indices([9, 1, 2, 4, 4]) == [(1, 2), (4, 4), (9, 9)]


def test_lerobot_v3_parquet_episode_dependencies(tmp_path):
    import pyarrow as pa
    import pyarrow.parquet as pq

    meta = tmp_path / "meta"
    meta.mkdir()
    episode_dir = meta / "episodes"
    episode_dir.mkdir()
    info = {
        "codebase_version": "v3.0",
        "total_episodes": 1,
        "total_frames": 5,
        "fps": 30,
        "robot_type": "arm",
        "data_path": "data/chunk-{chunk_index:03d}/file-{file_index:03d}.parquet",
    }
    (meta / "info.json").write_text(json.dumps(info))
    table = pa.Table.from_pylist(
        [
            {
                "episode_index": 0,
                "length": 5,
                "tasks": ["pick"],
                "source_id": "origin/dataset",
                "data": {"chunk_index": 2, "file_index": 7, "from": 0, "to": 5},
            }
        ]
    )
    pq.write_table(table, episode_dir / "part-000.parquet")
    result = inspect_dataset(tmp_path)
    assert result.format_name == "LeRobot v3"
    assert result.provenance_status == ProvenanceStatus.COMPLETE
    assert result.episodes[0].data_file == "data/chunk-002/file-007.parquet"
    assert result.episodes[0].frame_end == 5


def test_lerobot_v2_uses_explicit_path_templates(tmp_path):
    meta = tmp_path / "meta"
    meta.mkdir()
    info = {
        "codebase_version": "v2.1",
        "total_episodes": 2,
        "fps": 30,
        "chunks_size": 1000,
        "data_path": "data/chunk-{episode_chunk:03d}/file-{episode_index:06d}.parquet",
        "video_path": "videos/{video_key}/chunk-{episode_chunk:03d}/file-{episode_index:06d}.mp4",
        "features": {"observation.images.front": {"dtype": "video"}},
    }
    (meta / "info.json").write_text(json.dumps(info))
    (meta / "episodes.jsonl").write_text('{"episode_index":1001,"length":6,"tasks":["pick"]}\n')
    result = inspect_dataset(tmp_path)
    assert result.episodes[0].data_file == "data/chunk-001/file-001001.parquet"
    assert result.episodes[0].video_files == [
        "videos/observation.images.front/chunk-001/file-001001.mp4"
    ]
