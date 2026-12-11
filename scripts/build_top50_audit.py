"""Evaluate the top-50 snapshot only against captured, revision-pinned evidence."""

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
)
from robotledger.policy import evaluate

report = Path("reports/top-50-lerobot-audit.json")
data = json.loads(report.read_text())
evidence_root = Path("data/evidence")
for row in data["datasets"]:
    snapshot = DatasetSnapshot(
        repo_id=row["repo_id"],
        revision=row.get("revision"),
        publisher=row.get("publisher"),
        created_at=row.get("created_at"),
        modified_at=row.get("modified_at"),
        downloads_30d=row.get("downloads_30d"),
        likes=row.get("likes"),
        hub_license_declaration=row.get("hub_license_declaration"),
        gated=row.get("gated"),
        tags=row.get("tags", []),
        files=row.get("files", []),
        card_url=row.get("card_url"),
    )
    evidence_records = []
    findings = []
    for evidence_path in sorted(evidence_root.glob("*.json")):
        record = json.loads(evidence_path.read_text())
        if record["dataset_repo_id"] != row["repo_id"] or record["dataset_revision"] != row.get(
            "revision"
        ):
            continue
        evidence = Evidence(
            id=record["evidence_id"],
            url=record["source_url"],
            title=record["title"],
            authority=EvidenceAuthority(record["authority"]),
            scope=EvidenceScope(record["scope"]),
            observed_at=record["retrieved_at"],
            sha256=record["content_sha256"],
            excerpt=record["excerpt"],
            section_reference=record["section_reference"],
            revision=record["dataset_revision"],
            verification_status=EvidenceVerificationStatus(record["verification_status"]),
        )
        expression, commercial, attribution, restrictions = normalize(
            record["raw_license_declaration"]
        )
        findings.append(
            LicenseFinding(
                source_id=row["repo_id"],
                expression=expression,
                raw_declaration=record["raw_license_declaration"],
                commercial_use=commercial,
                attribution_required=attribution,
                restrictions=restrictions,
                evidence_ids=[evidence.id],
                scope=evidence.scope,
                confidence="verified-source-statement",
            )
        )
        evidence_records.append(evidence)
    result = evaluate(
        snapshot, findings, evidence_records, provenance_status=ProvenanceStatus.UNKNOWN
    )
    row["commercial_eligibility"] = result.commercial_eligibility.value
    row["verdict"] = result.verdict.value
    row["access_status"] = result.access_status.value
    row["provenance_status"] = result.provenance_status.value
    row["reason_codes"] = result.reason_codes
    row["reasons"] = result.reasons
    row["licenses"] = [finding.model_dump(mode="json") for finding in result.licenses]
    row["evidence"] = [item.model_dump(mode="json") for item in result.evidence]
blocked = sum(row["commercial_eligibility"] == "NC_BLOCKED" for row in data["datasets"])
unknown = sum(row["commercial_eligibility"] == "UNKNOWN" for row in data["datasets"])
data["source_terms_resolved_count"] = sum(bool(row["evidence"]) for row in data["datasets"])
data["source_terms_resolved"] = data["source_terms_resolved_count"] > 0
data["commercially_blocked_count"] = blocked
data["commercial_eligibility_unknown_count"] = unknown
complete_inventories = sum(bool(row.get("file_inventory_complete")) for row in data["datasets"])
partial_inventories = len(data["datasets"]) - complete_inventories
data["complete_file_inventories"] = complete_inventories
data["partial_file_inventories"] = partial_inventories
data["coverage_note"] = (
    f"Hub metadata and repository tree observations. Source terms were independently recorded for {data['source_terms_resolved_count']} of {len(data['datasets'])} repositories; constituent rights and episode provenance remain unresolved. {blocked} repository has a revision-pinned publisher statement with a non-commercial restriction; {unknown} remain UNKNOWN. File inventory is complete for {complete_inventories} repositories and partial for {partial_inventories}."
)
report.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
print(
    f"Evaluated {len(data['datasets'])} datasets: {blocked} NC_BLOCKED, {unknown} UNKNOWN; {data['source_terms_resolved_count']} with source evidence."
)
