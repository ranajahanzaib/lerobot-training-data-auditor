# Architecture

RobotLedger separates observations from interpretation and policy. Hub discovery captures repository metadata and immutable revisions. Source evidence records authority and scope. Licence normalization supports a bounded identifier set, and policy evaluation requires verified source evidence before it can clear a dataset. The CLI runs the Python engine locally; the API exposes stored snapshots and does not crawl repositories. The web app is a read-only dashboard for the checked-in top-50 report. Signing uses detached Ed25519 signatures.

## Current implementation boundary

The implementation includes Hub discovery, repository snapshots, conservative verdict handling, JSON and Markdown output, local manifest signing, bounded HTTPS fetching, provenance traversal, local episode metadata inspection, acquisition planning, persistence models, an Alembic migration, and a React dashboard. PostgreSQL models cover dataset revisions, evidence, audits, provenance edges, acquisition plans, manifests, trusted keys, jobs, watchlists, and change events. The API is read-only; durable job execution and end-to-end source and episode workflows are not implemented. The dashboard loads the checked-in top-50 observation and is not connected to the database API. The report contains one source-rights finding; other clearance remains unknown, and file inventories are incomplete.
