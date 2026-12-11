from __future__ import annotations

import os
from datetime import UTC, datetime
from uuid import uuid4

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    create_engine,
    select,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    Session,
    mapped_column,
    relationship,
    sessionmaker,
)
from sqlalchemy.types import JSON

JSON_VALUE = JSON().with_variant(JSONB, "postgresql")


class Base(DeclarativeBase):
    pass


class Dataset(Base):
    __tablename__ = "datasets"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repo_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    publisher: Mapped[str | None] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    revisions: Mapped[list[DatasetRevision]] = relationship(
        back_populates="dataset", cascade="all, delete-orphan"
    )


class DatasetRevision(Base):
    __tablename__ = "dataset_revisions"
    __table_args__ = (UniqueConstraint("dataset_id", "revision", name="uq_dataset_revision"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(
        ForeignKey("datasets.id", ondelete="CASCADE"), index=True
    )
    revision: Mapped[str] = mapped_column(String(64), index=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    metadata_json: Mapped[dict] = mapped_column(JSON_VALUE)
    dataset: Mapped[Dataset] = relationship(back_populates="revisions")


class DiscoveryRun(Base):
    __tablename__ = "discovery_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    query_json: Mapped[dict] = mapped_column(JSON_VALUE)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    result_count: Mapped[int] = mapped_column(Integer)


class EvidenceDocument(Base):
    __tablename__ = "evidence_documents"
    evidence_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    repo_id: Mapped[str] = mapped_column(String(255), index=True)
    revision: Mapped[str | None] = mapped_column(String(64), index=True)
    sha256: Mapped[str | None] = mapped_column(String(64), index=True)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )
    evidence_json: Mapped[dict] = mapped_column(JSON_VALUE)


class AuditRun(Base):
    __tablename__ = "audit_runs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    repo_id: Mapped[str] = mapped_column(String(255), index=True)
    revision: Mapped[str | None] = mapped_column(String(64), index=True)
    verdict: Mapped[str] = mapped_column(String(32), index=True)
    result_json: Mapped[dict] = mapped_column(JSON_VALUE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class AuditFinding(Base):
    __tablename__ = "audit_findings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    audit_id: Mapped[str] = mapped_column(
        ForeignKey("audit_runs.id", ondelete="CASCADE"), index=True
    )
    reason_code: Mapped[str] = mapped_column(String(64), index=True)
    detail: Mapped[str] = mapped_column(Text)


class ProvenanceEdgeRow(Base):
    __tablename__ = "provenance_edges"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source_id: Mapped[str] = mapped_column(String(255), index=True)
    target_id: Mapped[str] = mapped_column(String(255), index=True)
    relationship: Mapped[str] = mapped_column(String(64))
    verified: Mapped[bool] = mapped_column(default=False)
    evidence_ids: Mapped[list] = mapped_column(JSON_VALUE)
    revision: Mapped[str | None] = mapped_column(String(64))
    mapping_complete: Mapped[bool | None] = mapped_column(default=None)


class AcquisitionPlanRow(Base):
    __tablename__ = "acquisition_plans"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    repo_id: Mapped[str] = mapped_column(String(255), index=True)
    revision: Mapped[str | None] = mapped_column(String(64))
    plan_json: Mapped[dict] = mapped_column(JSON_VALUE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ManifestRow(Base):
    __tablename__ = "manifests"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    sha256: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    manifest_json: Mapped[dict] = mapped_column(JSON_VALUE)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ManifestSignature(Base):
    __tablename__ = "manifest_signatures"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    manifest_id: Mapped[str] = mapped_column(
        ForeignKey("manifests.id", ondelete="CASCADE"), index=True
    )
    algorithm: Mapped[str] = mapped_column(String(32))
    public_key: Mapped[str] = mapped_column(Text)
    signature: Mapped[str] = mapped_column(Text)
    fingerprint: Mapped[str] = mapped_column(String(64), index=True)


class TrustedKey(Base):
    __tablename__ = "trusted_keys"
    fingerprint: Mapped[str] = mapped_column(String(64), primary_key=True)
    public_key: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(32), index=True)
    added_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class Job(Base):
    __tablename__ = "jobs"
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    kind: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(32), index=True, default="QUEUED")
    payload: Mapped[dict] = mapped_column(JSON_VALUE)
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


class WatchlistEntry(Base):
    __tablename__ = "watchlist_entries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repo_id: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    revision: Mapped[str | None] = mapped_column(String(64))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC)
    )


class ChangeEvent(Base):
    __tablename__ = "change_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    repo_id: Mapped[str] = mapped_column(String(255), index=True)
    prior_revision: Mapped[str | None] = mapped_column(String(64))
    current_revision: Mapped[str | None] = mapped_column(String(64))
    change_type: Mapped[str] = mapped_column(String(64), index=True)
    details: Mapped[dict] = mapped_column(JSON_VALUE)
    observed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), index=True
    )


Index("ix_audit_repo_created", AuditRun.repo_id, AuditRun.created_at)


def make_engine(url: str | None = None):
    database_url = url or os.getenv(
        "DATABASE_URL",
        "postgresql+psycopg://robotledger:local-only-change-me@localhost:5432/robotledger",
    )
    options = {"pool_pre_ping": True}
    if database_url.startswith("sqlite"):
        options["connect_args"] = {"check_same_thread": False}
    return create_engine(database_url, **options)


def make_session_factory(engine):
    return sessionmaker(engine, class_=Session, expire_on_commit=False)


def persist_audit(session: Session, result: dict) -> AuditRun:
    dataset = result.get("dataset", {})
    repo_id = dataset.get("repo_id")
    if not repo_id:
        raise ValueError("Audit result is missing dataset.repo_id")
    revision = dataset.get("revision")
    row = session.scalar(select(Dataset).where(Dataset.repo_id == repo_id))
    if row is None:
        row = Dataset(repo_id=repo_id, publisher=dataset.get("publisher"))
        session.add(row)
        session.flush()
    elif dataset.get("publisher") and not row.publisher:
        row.publisher = dataset["publisher"]
    if revision:
        rev_row = session.scalar(
            select(DatasetRevision).where(
                DatasetRevision.dataset_id == row.id, DatasetRevision.revision == revision
            )
        )
        if rev_row is None:
            session.add(
                DatasetRevision(dataset_id=row.id, revision=revision, metadata_json=dataset)
            )
    audit = AuditRun(
        repo_id=repo_id,
        revision=revision,
        verdict=result.get("verdict", "UNKNOWN"),
        result_json=result,
    )
    session.add(audit)
    session.flush()
    for reason in result.get("reasons", []):
        session.add(AuditFinding(audit_id=audit.id, reason_code="UNCLASSIFIED", detail=str(reason)))
    return audit
