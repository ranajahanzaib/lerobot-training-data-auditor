# Acquisition planning

The acquisition planner accepts explicitly selected physical files, merges duplicate paths, reports known storage and transfer sizes, and blocks plans when a required size or content eligibility is unknown or a byte budget is exceeded. It does not download files or infer file dependencies from episode metadata. Episode-to-shard dependency resolution and end-to-end selective acquisition are not available yet.

Hub discovery records file metadata where the API provides it. The checked-in top-50 inventories are incomplete, so they cannot support a complete storage estimate or acquisition plan.
