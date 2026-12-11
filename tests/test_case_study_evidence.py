import json
from pathlib import Path

from robotledger.licensing import normalize
from robotledger.models import (
    DatasetSnapshot,
    Evidence,
    EvidenceAuthority,
    EvidenceScope,
    EvidenceVerificationStatus,
    LicenseFinding,
    ProvenanceStatus,
    Verdict,
)
from robotledger.policy import evaluate


def test_agibot_revision_pinned_publisher_terms_produce_noncommercial_block():
    record = json.loads(Path("data/evidence/agibot-world-2026-revision.json").read_text())
    expression, commercial, attribution, restrictions = normalize(record["raw_license_declaration"])
    evidence = Evidence(
        id=record["evidence_id"],
        url=record["source_url"],
        title=record["title"],
        authority=EvidenceAuthority(record["authority"]),
        scope=EvidenceScope(record["scope"]),
        observed_at=record["retrieved_at"],
        sha256=record["content_sha256"],
        excerpt=record["excerpt"],
        revision=record["dataset_revision"],
        verification_status=EvidenceVerificationStatus(record["verification_status"]),
    )
    finding = LicenseFinding(
        source_id=record["dataset_repo_id"],
        expression=expression,
        raw_declaration=record["raw_license_declaration"],
        commercial_use=commercial,
        attribution_required=attribution,
        restrictions=restrictions,
        evidence_ids=[evidence.id],
        scope=evidence.scope,
    )
    result = evaluate(
        DatasetSnapshot(
            repo_id=record["dataset_repo_id"], revision=record["dataset_revision"], gated=False
        ),
        [finding],
        [evidence],
        provenance_status=ProvenanceStatus.UNKNOWN,
    )
    assert result.verdict == Verdict.NC_BLOCKED
    assert result.commercial_eligibility == Verdict.NC_BLOCKED
    assert result.provenance_status == ProvenanceStatus.UNKNOWN
