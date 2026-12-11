from __future__ import annotations

from datetime import UTC, datetime
from enum import StrEnum

from pydantic import BaseModel, Field, HttpUrl


class Verdict(StrEnum):
    CLEAR = "CLEAR"
    CLEAR_WITH_ATTRIBUTION = "CLEAR_WITH_ATTRIBUTION"
    NC_BLOCKED = "NC_BLOCKED"
    GATED = "GATED"
    UNKNOWN = "UNKNOWN"


class AccessStatus(StrEnum):
    PUBLIC = "PUBLIC"
    GATED_UNVERIFIED = "GATED_UNVERIFIED"
    AUTHORIZED = "AUTHORIZED"
    UNKNOWN = "UNKNOWN"


class ProvenanceStatus(StrEnum):
    COMPLETE = "COMPLETE"
    PARTIAL = "PARTIAL"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"


class EvidenceScope(StrEnum):
    DATASET = "DATASET"
    EPISODE_SOURCE = "EPISODE_SOURCE"
    ANNOTATIONS = "ANNOTATIONS"
    VIDEO = "VIDEO"
    IMAGES = "IMAGES"
    CODE = "CODE"
    MODEL_WEIGHTS = "MODEL_WEIGHTS"
    DOCUMENTATION = "DOCUMENTATION"
    ACCESS_AGREEMENT = "ACCESS_AGREEMENT"
    UNKNOWN = "UNKNOWN"


class EvidenceVerificationStatus(StrEnum):
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
    CONFLICTING = "CONFLICTING"
    SUPERSEDED = "SUPERSEDED"


class EvidenceAuthority(StrEnum):
    SOURCE_ISSUED = "SOURCE_ISSUED"
    PUBLISHER_STATEMENT = "PUBLISHER_STATEMENT"
    REPOSITORY_METADATA = "REPOSITORY_METADATA"
    RESEARCH_PAPER = "RESEARCH_PAPER"
    THIRD_PARTY = "THIRD_PARTY"
    INFERRED = "INFERRED"
    UNVERIFIED = "UNVERIFIED"


class Evidence(BaseModel):
    id: str
    url: HttpUrl | None = None
    title: str
    authority: EvidenceAuthority
    scope: EvidenceScope = EvidenceScope.UNKNOWN
    observed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    sha256: str | None = None
    excerpt: str | None = None
    section_reference: str | None = None
    revision: str | None = None
    verification_status: EvidenceVerificationStatus = EvidenceVerificationStatus.UNVERIFIED


class LicenseFinding(BaseModel):
    source_id: str | None = None
    expression: str | None = None
    raw_declaration: str | None = None
    commercial_use: bool | None = None
    attribution_required: bool | None = None
    redistribution_allowed: bool | None = None
    restrictions: list[str] = Field(default_factory=list)
    evidence_ids: list[str] = Field(default_factory=list)
    scope: EvidenceScope = EvidenceScope.UNKNOWN
    confidence: str = "unknown"


class DatasetSnapshot(BaseModel):
    repo_id: str
    revision: str | None = None
    publisher: str | None = None
    created_at: datetime | None = None
    modified_at: datetime | None = None
    downloads_30d: int | None = None
    downloads_all_time: int | None = None
    likes: int | None = None
    hub_license_declaration: str | None = None
    gated: str | bool | None = None
    tags: list[str] = Field(default_factory=list)
    files: list[dict] = Field(default_factory=list)
    card_url: str | None = None
    observed_at: datetime = Field(default_factory=lambda: datetime.now(UTC))


class AuditResult(BaseModel):
    dataset: DatasetSnapshot
    verdict: Verdict
    commercial_eligibility: Verdict
    access_status: AccessStatus
    provenance_status: ProvenanceStatus
    reasons: list[str] = Field(default_factory=list)
    reason_codes: list[str] = Field(default_factory=list)
    licenses: list[LicenseFinding] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
