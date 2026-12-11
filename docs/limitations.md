# Limitations

The current top-50 snapshot captures Hub metadata and a bounded file-tree observation at immutable revisions. All 50 file inventories are marked incomplete. Source terms have been independently recorded for one repository; 49 remain unresolved. The remaining required case studies (Open X-Embodiment, BridgeData V2, DROID and Open-HumanWAM-50K) have not been completed, and episode-level mappings for the top 50 are absent.

The codebase includes bounded HTTPS fetching, provenance traversal, v2/v3 metadata adapters, acquisition planning, policy evaluation, detached signing, SQLAlchemy persistence models, an Alembic migration, and read-only API routes. These components are not yet joined into a complete audit workflow: discovery does not automatically resolve source evidence; parsed episode dependencies are not connected to acquisition plans; durable job execution, change monitoring, and most planned UI workflows are absent. The existing UI is an overview and dataset table.

Hub observations are time-sensitive and must be refreshed with the live CLI. Restricted or gated data must only be accessed with authorization. Ambiguous terms and model-weight questions require qualified legal review.
