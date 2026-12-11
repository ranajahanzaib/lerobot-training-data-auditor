from __future__ import annotations

import hashlib

from .models import Evidence, EvidenceAuthority, EvidenceScope


def evidence_from_observation(
    *,
    evidence_id: str,
    title: str,
    url: str,
    authority: EvidenceAuthority,
    scope: EvidenceScope,
    body: bytes,
    excerpt: str | None = None,
    section_reference: str | None = None,
    revision: str | None = None,
) -> Evidence:
    """Create a traceable evidence record; caller supplies interpretation and authority."""
    digest = hashlib.sha256(body).hexdigest()
    return Evidence(
        id=evidence_id,
        title=title,
        url=url,
        authority=authority,
        scope=scope,
        sha256=digest,
        excerpt=excerpt,
        section_reference=section_reference,
        revision=revision,
        verification_status="OBSERVED",
    )
