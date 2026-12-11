from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from .models import ProvenanceStatus


class Relationship(StrEnum):
    ORIGINAL_SOURCE = "ORIGINAL_SOURCE"
    DERIVED_FROM = "DERIVED_FROM"
    CONVERTED_FROM = "CONVERTED_FROM"
    AGGREGATES = "AGGREGATES"
    CONTAINS_EPISODES_FROM = "CONTAINS_EPISODES_FROM"
    ANNOTATED_FROM = "ANNOTATED_FROM"
    REPACKAGED_FROM = "REPACKAGED_FROM"
    FILTERED_FROM = "FILTERED_FROM"
    MERGED_FROM = "MERGED_FROM"
    MIRROR_OF = "MIRROR_OF"


class ProvenanceEdge(BaseModel):
    source_id: str
    target_id: str
    relationship: Relationship
    evidence_ids: list[str] = Field(default_factory=list)
    verified: bool = False
    observed_at: str | None = None
    revision: str | None = None
    mapping_complete: bool | None = None


class OriginResolution(BaseModel):
    target_id: str
    origins: list[str] = Field(default_factory=list)
    status: ProvenanceStatus
    cycles: list[list[str]] = Field(default_factory=list)
    duplicate_paths: bool = False
    unresolved_edges: list[ProvenanceEdge] = Field(default_factory=list)


def detect_cycles(edges: list[ProvenanceEdge]) -> list[list[str]]:
    adjacency: dict[str, list[str]] = {}
    for edge in edges:
        adjacency.setdefault(edge.source_id, []).append(edge.target_id)
    state: dict[str, int] = {}
    stack: list[str] = []
    cycles: set[tuple[str, ...]] = set()

    def visit(node: str) -> None:
        state[node] = 1
        stack.append(node)
        for child in adjacency.get(node, []):
            if state.get(child, 0) == 0:
                visit(child)
            elif state.get(child) == 1:
                cycle = stack[stack.index(child) :]
                rotations = [tuple(cycle[i:] + cycle[:i]) for i in range(len(cycle))]
                cycles.add(min(rotations))
        stack.pop()
        state[node] = 2

    for node in set(adjacency) | {target for targets in adjacency.values() for target in targets}:
        if state.get(node, 0) == 0:
            visit(node)
    return [list(cycle) for cycle in sorted(cycles)]


def resolve_origins(target_id: str, edges: list[ProvenanceEdge]) -> OriginResolution:
    cycles = detect_cycles(edges)
    if any(target_id in cycle for cycle in cycles):
        return OriginResolution(
            target_id=target_id, status=ProvenanceStatus.AMBIGUOUS, cycles=cycles
        )
    incoming: dict[str, list[ProvenanceEdge]] = {}
    for edge in edges:
        incoming.setdefault(edge.target_id, []).append(edge)
    origins: set[str] = set()
    unresolved: list[ProvenanceEdge] = []
    paths: list[str] = []
    visiting: set[str] = set()

    def walk(node: str) -> None:
        if node in visiting:
            return
        parents = incoming.get(node, [])
        if not parents:
            origins.add(node)
            paths.append(node)
            return
        verified = [edge for edge in parents if edge.verified and edge.evidence_ids]
        unresolved.extend(edge for edge in parents if edge not in verified)
        for edge in verified:
            visiting.add(node)
            walk(edge.source_id)
            visiting.discard(node)

    walk(target_id)
    if unresolved:
        status = ProvenanceStatus.PARTIAL if origins else ProvenanceStatus.UNKNOWN
    elif origins:
        status = ProvenanceStatus.COMPLETE
    else:
        status = ProvenanceStatus.UNKNOWN
    unique_count = len(origins)
    duplicate_paths = len(paths) > unique_count
    return OriginResolution(
        target_id=target_id,
        origins=sorted(origins),
        status=status,
        cycles=cycles,
        duplicate_paths=duplicate_paths,
        unresolved_edges=unresolved,
    )
