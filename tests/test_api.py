from fastapi.testclient import TestClient
from robotledger.storage import AuditRun, Base, Dataset, make_session_factory
from sqlalchemy import create_engine

from apps.api import main


def test_read_only_api_paginates_persisted_records(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'api.db'}")
    Base.metadata.create_all(engine)
    factory = make_session_factory(engine)
    with factory.begin() as session:
        session.add_all(
            [
                Dataset(repo_id="org/data", publisher="org"),
                Dataset(repo_id="org/other", publisher="org"),
            ]
        )
        session.add_all(
            [
                AuditRun(
                    repo_id="org/data", revision="abc", verdict="UNKNOWN", result_json={"n": 1}
                ),
                AuditRun(repo_id="org/data", revision="def", verdict="GATED", result_json={"n": 2}),
            ]
        )

    def override_session():
        with factory() as session:
            yield session

    main.app.dependency_overrides[main.get_session] = override_session
    try:
        client = TestClient(main.app)
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/ready").json() == {"status": "ready"}
        overview = client.get("/api/v1/overview").json()
        assert overview == {
            "datasets": 2,
            "audits": 2,
            "latest_verdicts": {"UNKNOWN": 1, "GATED": 1},
        }
        page = client.get("/api/v1/datasets?limit=1").json()
        assert page["items"][0]["repo_id"] == "org/data"
        assert page["next_cursor"] == 1
        audits = client.get("/api/v1/audits?repo_id=org/data").json()
        assert len(audits["items"]) == 2
        assert {item["verdict"] for item in audits["items"]} == {"UNKNOWN", "GATED"}
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()
