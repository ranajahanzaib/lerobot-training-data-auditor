from robotledger.licensing import normalize
from robotledger.models import (
    AccessStatus,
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


def snapshot(**kwargs):
    return DatasetSnapshot(repo_id="sample/dataset", revision="abc123", **kwargs)


def verified_evidence(scope=EvidenceScope.DATASET, authority=EvidenceAuthority.SOURCE_ISSUED):
    return [
        Evidence(
            id="terms",
            title="Publisher terms",
            authority=authority,
            scope=scope,
            verification_status=EvidenceVerificationStatus.VERIFIED,
        )
    ]


def test_hub_declaration_does_not_establish_rights():
    assert (
        evaluate(snapshot(hub_license_declaration="cc-by-4.0"), [], []).verdict == Verdict.UNKNOWN
    )


def test_verified_noncommercial_source_is_blocked():
    evidence = verified_evidence()
    finding = LicenseFinding(
        expression="CC-BY-NC-4.0",
        commercial_use=False,
        evidence_ids=["terms"],
        scope=EvidenceScope.DATASET,
    )
    result = evaluate(snapshot(), [finding], evidence, provenance_status=ProvenanceStatus.COMPLETE)
    assert result.verdict == Verdict.NC_BLOCKED
    assert result.commercial_eligibility == Verdict.NC_BLOCKED


def test_attribution_and_incomplete_lineage_are_not_cleared():
    evidence = verified_evidence()
    finding = LicenseFinding(
        expression="CC-BY-4.0",
        commercial_use=True,
        attribution_required=True,
        evidence_ids=["terms"],
        scope=EvidenceScope.DATASET,
    )
    result = evaluate(snapshot(), [finding], evidence)
    assert result.commercial_eligibility == Verdict.UNKNOWN
    result = evaluate(snapshot(), [finding], evidence, provenance_status=ProvenanceStatus.COMPLETE)
    assert result.verdict == Verdict.CLEAR_WITH_ATTRIBUTION


def test_gating_does_not_hide_noncommercial_finding():
    evidence = verified_evidence()
    finding = LicenseFinding(
        expression="CC-BY-NC-4.0",
        commercial_use=False,
        evidence_ids=["terms"],
        scope=EvidenceScope.DATASET,
    )
    result = evaluate(
        snapshot(gated="manual"), [finding], evidence, provenance_status=ProvenanceStatus.COMPLETE
    )
    assert result.verdict == Verdict.GATED
    assert result.commercial_eligibility == Verdict.NC_BLOCKED
    assert result.access_status == AccessStatus.GATED_UNVERIFIED


def test_third_party_summary_does_not_clear_dataset():
    evidence = verified_evidence(authority=EvidenceAuthority.THIRD_PARTY)
    finding = LicenseFinding(
        expression="CC-BY-4.0",
        commercial_use=True,
        evidence_ids=["terms"],
        scope=EvidenceScope.DATASET,
    )
    assert evaluate(snapshot(), [finding], evidence).verdict == Verdict.UNKNOWN


def test_evidence_scope_must_match_finding_scope():
    evidence = verified_evidence(EvidenceScope.CODE)
    finding = LicenseFinding(
        expression="MIT", commercial_use=True, evidence_ids=["terms"], scope=EvidenceScope.DATASET
    )
    assert evaluate(snapshot(), [finding], evidence).commercial_eligibility == Verdict.UNKNOWN


def test_normalization_preserves_unknowns():
    assert normalize("CC-BY-NC-4.0")[1] is False
    assert normalize("research use only")[1] is None


def test_share_alike_needs_review_even_with_commercial_permission():
    evidence = verified_evidence()
    finding = LicenseFinding(
        expression="CC-BY-SA-4.0",
        commercial_use=True,
        attribution_required=True,
        restrictions=["SHARE_ALIKE_REVIEW"],
        evidence_ids=["terms"],
        scope=EvidenceScope.DATASET,
    )
    result = evaluate(snapshot(), [finding], evidence, provenance_status=ProvenanceStatus.COMPLETE)
    assert result.commercial_eligibility == Verdict.UNKNOWN
    assert "SHARE_ALIKE_REVIEW" in result.reason_codes
