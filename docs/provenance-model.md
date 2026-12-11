# Provenance model

Repository observations are identified by Hugging Face repository ID and commit SHA. The provenance engine traverses relationships that carry evidence and a verified status, reports unresolved edges, and detects cycles and duplicate paths. Relationship records support source and target IDs, relation type, evidence references, revision, observation time, and mapping completeness.

The database schema includes provenance-edge storage, but the CLI and API do not yet provide a complete workflow for collecting, reviewing, and persisting provenance evidence. No verified source relationships are included in the current top-50 snapshot. Similar names or task descriptions do not establish lineage.
