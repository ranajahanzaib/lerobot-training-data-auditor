from robotledger.acquisition import AcquisitionFile, SizeConfidence, plan_files


def test_unknown_size_is_not_zero_and_blocks_plan():
    plan = plan_files([AcquisitionFile(path="data/chunk.parquet", selected=True, size_bytes=None)])
    assert plan.physical_size_bytes is None
    assert plan.size_confidence == SizeConfidence.UNKNOWN
    assert plan.blocked


def test_mixed_content_file_is_blocked_and_cache_reduces_transfer():
    plan = plan_files(
        [
            AcquisitionFile(
                path="data/a.parquet",
                selected=True,
                size_bytes=10,
                cached=True,
                eligible_content_only=True,
                required_by_episode_ids=[1],
            ),
            AcquisitionFile(
                path="videos/all.mp4",
                selected=True,
                size_bytes=20,
                eligible_content_only=False,
                required_by_episode_ids=[1, 2],
            ),
        ]
    )
    assert plan.physical_size_bytes == 30
    assert plan.transfer_size_bytes == 20
    assert plan.blocked
    assert plan.blockers


def test_partial_inventory_exposes_uncertainty():
    plan = plan_files(
        [AcquisitionFile(path="x", selected=True, size_bytes=12)], inventory_complete=False
    )
    assert plan.size_confidence == SizeConfidence.PARTIAL


def test_duplicate_physical_files_are_counted_once():
    plan = plan_files(
        [
            AcquisitionFile(
                path="data/a.parquet",
                selected=True,
                size_bytes=10,
                eligible_content_only=True,
                required_by_episode_ids=[1],
            ),
            AcquisitionFile(
                path="data/a.parquet",
                selected=True,
                size_bytes=10,
                eligible_content_only=True,
                required_by_episode_ids=[2],
            ),
        ]
    )
    assert len(plan.required_files) == 1
    assert plan.physical_size_bytes == 10
    assert plan.selected_episode_ids == [1, 2]


def test_unsafe_paths_are_rejected():
    import pytest

    with pytest.raises(ValueError):
        AcquisitionFile(path="../../secret", selected=True, size_bytes=1)
