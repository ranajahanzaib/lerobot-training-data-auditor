from __future__ import annotations

from .models import (
    AccessStatus,
    AuditResult,
    DatasetSnapshot,
    Evidence,
    EvidenceAuthority,
    EvidenceScope,
    EvidenceVerificationStatus,
    LicenseFinding,
    ProvenanceStatus,
    Verdict,
)

TRUSTED_AUTHORITIES = {EvidenceAuthority.SOURCE_ISSUED, EvidenceAuthority.PUBLISHER_STATEMENT}
DATA_SCOPES = {EvidenceScope.DATASET, EvidenceScope.EPISODE_SOURCE}


def evaluate(
    snapshot: DatasetSnapshot,
    findings: list[LicenseFinding],
    evidence: list[Evidence],
    *,
    provenance_status: ProvenanceStatus = ProvenanceStatus.UNKNOWN,
    access_authorized: bool = False,
) -> AuditResult:
    """Evaluate evidence and access independently; repository declarations never clear rights."""
    evidence_by_id = {item.id: item for item in evidence}
    trusted: list[LicenseFinding] = []
    for finding in findings:
        if finding.scope not in DATA_SCOPES:
            continue
        if any(
            evidence_id in evidence_by_id
            and evidence_by_id[evidence_id].authority in TRUSTED_AUTHORITIES
            and evidence_by_id[evidence_id].scope == finding.scope
            and evidence_by_id[evidence_id].verification_status
            == EvidenceVerificationStatus.VERIFIED
            for evidence_id in finding.evidence_ids
        ):
            trusted.append(finding)

    reasons: list[str] = []
    codes: list[str] = []
    if not trusted:
        commercial = Verdict.UNKNOWN
        reasons.append(
            "No verified source-issued dataset terms were supplied; Hub declarations alone do not establish data rights."
        )
        codes.append("NO_SOURCE_LICENSE")
    elif any(f.commercial_use is False for f in trusted):
        commercial = Verdict.NC_BLOCKED
        reasons.append(
            "At least one verified source term conflicts with the selected commercial-training policy."
        )
        codes.append("NON_COMMERCIAL_RESTRICTION")
    elif any(f.commercial_use is None for f in trusted):
        commercial = Verdict.UNKNOWN
        reasons.append("At least one source term has unresolved commercial-use meaning.")
        codes.append("CUSTOM_TERMS_REVIEW")
    else:
        by_source: dict[str, set[str | None]] = {}
        for finding in trusted:
            by_source.setdefault(finding.source_id or snapshot.repo_id, set()).add(
                finding.expression
            )
        if any(len(expressions) > 1 for expressions in by_source.values()):
            commercial = Verdict.UNKNOWN
            reasons.append("Conflicting terms were observed for the same source.")
            codes.append("SOURCE_LICENSE_CONFLICT")
        elif provenance_status != ProvenanceStatus.COMPLETE:
            commercial = Verdict.UNKNOWN
            reasons.append(
                "Source terms may permit commercial use, but provenance coverage is not complete."
            )
            codes.append("SOURCE_MAPPING_INCOMPLETE")
        elif any(
            set(f.restrictions)
            & {"SHARE_ALIKE_REVIEW", "NO_DERIVATIVES_REVIEW", "CUSTOM_TERMS_REVIEW"}
            for f in trusted
        ):
            commercial = Verdict.UNKNOWN
            reasons.append(
                "The licence has additional share-alike, no-derivatives, or custom terms requiring review."
            )
            if any("SHARE_ALIKE_REVIEW" in f.restrictions for f in trusted):
                codes.append("SHARE_ALIKE_REVIEW")
            if any("NO_DERIVATIVES_REVIEW" in f.restrictions for f in trusted):
                codes.append("NO_DERIVATIVES_REVIEW")
            if any("CUSTOM_TERMS_REVIEW" in f.restrictions for f in trusted):
                codes.append("CUSTOM_TERMS_REVIEW")
        elif any(f.attribution_required for f in trusted):
            commercial = Verdict.CLEAR_WITH_ATTRIBUTION
            reasons.append(
                "Verified source terms permit commercial use subject to attribution obligations."
            )
            codes.append("ATTRIBUTION_REQUIRED")
        else:
            commercial = Verdict.CLEAR
            reasons.append("Verified source terms satisfy the configured commercial-use screen.")

    if snapshot.gated:
        if access_authorized:
            access = AccessStatus.AUTHORIZED
            reasons.append(
                "Gated access is recorded as authorized; agreement terms remain separately reviewable."
            )
        else:
            access = AccessStatus.GATED_UNVERIFIED
            reasons.append("Repository access is gated and authorization has not been recorded.")
            codes.append("ACCESS_NOT_GRANTED")
    elif snapshot.gated is False:
        access = AccessStatus.PUBLIC
    else:
        access = AccessStatus.UNKNOWN
        reasons.append("Access mode is not known.")

    if access == AccessStatus.GATED_UNVERIFIED:
        verdict = Verdict.GATED
    elif commercial in {Verdict.NC_BLOCKED, Verdict.UNKNOWN}:
        verdict = commercial
    else:
        verdict = commercial
    return AuditResult(
        dataset=snapshot,
        verdict=verdict,
        commercial_eligibility=commercial,
        access_status=access,
        provenance_status=provenance_status,
        reasons=reasons,
        reason_codes=codes,
        licenses=findings,
        evidence=evidence,
    )
