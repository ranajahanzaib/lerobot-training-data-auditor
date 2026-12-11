"""Read-only API for persisted, reproducible audit snapshots."""

from collections.abc import Generator

from fastapi import Depends, FastAPI, HTTPException, Query
from robotledger.storage import (
    AuditRun,
    Dataset,
    make_engine,
    make_session_factory,
)
from sqlalchemy import func, select, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

app = FastAPI(
    title="RobotLedger API", version="0.1.0", description="Evidence-backed dataset audit snapshots"
)
engine = make_engine()
SessionFactory = make_session_factory(engine)


def get_session() -> Generator[Session, None, None]:
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready(session: Session = Depends(get_session)):
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database is not ready") from exc
    return {"status": "ready"}


@app.get("/api/v1/overview")
def overview(session: Session = Depends(get_session)):
    try:
        return {
            "datasets": session.scalar(select(func.count(Dataset.id))) or 0,
            "audits": session.scalar(select(func.count(AuditRun.id))) or 0,
            "latest_verdicts": {
                verdict: count
                for verdict, count in session.execute(
                    select(AuditRun.verdict, func.count(AuditRun.id)).group_by(AuditRun.verdict)
                ).all()
            },
        }
    except SQLAlchemyError as exc:
        raise HTTPException(503, "Database is not ready") from exc


@app.get("/api/v1/datasets")
def list_datasets(
    limit: int = Query(50, ge=1, le=100),
    cursor: int = Query(0, ge=0),
    session: Session = Depends(get_session),
):
    rows = session.scalars(
        select(Dataset).order_by(Dataset.id).offset(cursor).limit(limit + 1)
    ).all()
    more = len(rows) > limit
    rows = rows[:limit]
    return {
        "items": [
            {
                "id": row.id,
                "repo_id": row.repo_id,
                "publisher": row.publisher,
                "revisions": [item.revision for item in row.revisions],
            }
            for row in rows
        ],
        "next_cursor": cursor + limit if more else None,
    }


@app.get("/api/v1/datasets/{repo_id:path}/revisions")
def dataset_revisions(repo_id: str, session: Session = Depends(get_session)):
    row = session.scalar(select(Dataset).where(Dataset.repo_id == repo_id))
    if row is None:
        raise HTTPException(404, "Dataset not found")
    return [
        {"revision": item.revision, "observed_at": item.observed_at, "metadata": item.metadata_json}
        for item in row.revisions
    ]


@app.get("/api/v1/audits")
def list_audits(
    limit: int = Query(50, ge=1, le=100),
    cursor: int = Query(0, ge=0),
    repo_id: str | None = None,
    session: Session = Depends(get_session),
):
    query = select(AuditRun).order_by(AuditRun.created_at.desc(), AuditRun.id)
    if repo_id:
        query = query.where(AuditRun.repo_id == repo_id)
    rows = session.scalars(query.offset(cursor).limit(limit + 1)).all()
    more = len(rows) > limit
    rows = rows[:limit]
    return {
        "items": [
            {
                "id": row.id,
                "repo_id": row.repo_id,
                "revision": row.revision,
                "verdict": row.verdict,
                "created_at": row.created_at,
                "result": row.result_json,
            }
            for row in rows
        ],
        "next_cursor": cursor + limit if more else None,
    }
