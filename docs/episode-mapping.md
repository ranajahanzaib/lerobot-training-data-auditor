# Episode metadata and lineage

The local metadata inspector reads LeRobot v2 JSONL and v3 episode Parquet metadata (the v3 reader requires the `parquet` extra). It extracts episode identifiers, declared source IDs, frame ranges, and referenced data or video files when those fields are present. It does not establish that a declared source ID is accurate or connect each episode to independently verified source terms.

The current top-50 snapshot has no verified episode-source mappings. Repository-level clearance must not be described as episode-level clearance. Similar task names or file names are not evidence of lineage.
