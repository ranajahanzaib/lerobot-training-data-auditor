from robotledger.models import ProvenanceStatus
from robotledger.provenance import ProvenanceEdge, Relationship, detect_cycles, resolve_origins


def edge(source, target, verified=True):
    return ProvenanceEdge(
        source_id=source,
        target_id=target,
        relationship=Relationship.DERIVED_FROM,
        verified=verified,
        evidence_ids=["doc"] if verified else [],
    )


def test_resolves_recursive_sources_and_duplicate_paths():
    edges = [
        edge("origin", "left"),
        edge("origin", "right"),
        edge("left", "mix"),
        edge("right", "mix"),
    ]
    result = resolve_origins("mix", edges)
    assert result.origins == ["origin"]
    assert result.status == ProvenanceStatus.COMPLETE
    assert result.duplicate_paths


def test_unverified_edge_keeps_partial_or_unknown():
    result = resolve_origins("derived", [edge("origin", "derived", verified=False)])
    assert result.status == ProvenanceStatus.UNKNOWN
    assert result.unresolved_edges


def test_cycles_are_detected():
    edges = [edge("a", "b"), edge("b", "a")]
    assert detect_cycles(edges) == [["a", "b"]]
    assert resolve_origins("a", edges).status == ProvenanceStatus.AMBIGUOUS
