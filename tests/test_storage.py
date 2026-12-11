from robotledger.storage import (
    AuditRun,
    Base,
    Dataset,
    DatasetRevision,
    make_session_factory,
    persist_audit,
)
from sqlalchemy import create_engine, func, select


def test_persist_audit_is_repeatable_and_preserves_revisions(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'robotledger.db'}")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    result = {
        "dataset": {"repo_id": "org/data", "publisher": "org", "revision": "abc123"},
        "verdict": "UNKNOWN",
        "reasons": ["No source terms"],
    }
    with factory.begin() as session:
        first = persist_audit(session, result)
        first_id = first.id
    with factory.begin() as session:
        second = persist_audit(session, result)
        assert second.id != first_id
        assert session.scalar(select(func.count(Dataset.id))) == 1
        assert session.scalar(select(func.count(DatasetRevision.id))) == 1
        assert session.scalar(select(func.count(AuditRun.id))) == 2
        assert session.scalar(select(Dataset)).repo_id == "org/data"
    engine.dispose()
