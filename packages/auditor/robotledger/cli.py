from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

import typer
from rich.console import Console

from .discovery import QUERY, discover_top
from .licensing import normalize
from .models import DatasetSnapshot, Evidence, EvidenceAuthority, EvidenceScope
from .policy import evaluate
from .signing import generate_key, sign, verify
from .storage import make_engine, make_session_factory, persist_audit

app = typer.Typer(no_args_is_help=True, help="Evidence-backed robotics dataset auditing")
console = Console()


@app.command()
def discover(
    limit: int = typer.Option(50, min=1, max=1000),
    out: Path = typer.Option(Path("reports/discovery.json")),
    search: str | None = None,
):
    """Discover LeRobot tagged datasets by reported Hub downloads."""
    if search:
        from huggingface_hub import HfApi

        api = HfApi(token=os.getenv("HF_TOKEN"))
        items = list(
            api.list_datasets(
                search=search,
                limit=limit,
                sort="downloads",
                expand=["downloads", "likes", "tags", "gated", "sha", "siblings", "cardData"],
            )
        )
        snapshots = []
        for item in items:
            siblings = getattr(item, "siblings", []) or []
            snapshots.append(
                DatasetSnapshot(
                    repo_id=item.id,
                    revision=getattr(item, "sha", None),
                    publisher=getattr(item, "author", None),
                    downloads_30d=getattr(item, "downloads", None),
                    likes=getattr(item, "likes", None),
                    tags=list(getattr(item, "tags", []) or []),
                    gated=getattr(item, "gated", None),
                    files=[
                        {
                            "path": getattr(f, "rfilename", None),
                            "size_bytes": getattr(f, "size", None),
                        }
                        for f in siblings
                    ],
                    card_url=f"https://huggingface.co/datasets/{item.id}",
                )
            )
    else:
        snapshots = discover_top(limit, os.getenv("HF_TOKEN"))
    payload = {
        "query": {**QUERY, "limit": limit, "search": search},
        "ranking": "Hugging Face Hub reported downloads (30-day window); returned order",
        "observed_at": datetime.now(UTC).isoformat(),
        "count": len(snapshots),
        "datasets": [x.model_dump(mode="json") for x in snapshots],
    }
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    console.print(f"Saved {len(snapshots)} observed repositories to {out}")


@app.command()
def audit(
    repo_id: str, revision: str | None = None, out: Path = typer.Option(Path("reports/audit.json"))
):
    """Snapshot a public Hub dataset and record a conservative UNKNOWN decision pending evidence review."""
    from huggingface_hub import HfApi

    info = HfApi(token=os.getenv("HF_TOKEN")).dataset_info(
        repo_id, revision=revision, files_metadata=True
    )
    snap = DatasetSnapshot(
        repo_id=info.id,
        revision=info.sha,
        publisher=getattr(info, "author", None),
        created_at=getattr(info, "created_at", None),
        modified_at=getattr(info, "last_modified", None),
        downloads_30d=getattr(info, "downloads", None),
        downloads_all_time=getattr(info, "downloads_all_time", None),
        likes=getattr(info, "likes", None),
        gated=getattr(info, "gated", None),
        tags=list(getattr(info, "tags", []) or []),
        hub_license_declaration=getattr(getattr(info, "card_data", None), "license", None),
        files=[
            {"path": f.rfilename, "size_bytes": getattr(f, "size", None)}
            for f in (info.siblings or [])
        ],
        card_url=f"https://huggingface.co/datasets/{info.id}",
    )
    evidence = [
        Evidence(
            id="hub-repository",
            url=snap.card_url,
            title="Hugging Face repository metadata",
            authority=EvidenceAuthority.REPOSITORY_METADATA,
            scope=EvidenceScope.UNKNOWN,
        )
    ]
    result = evaluate(snap, [], evidence)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(result.model_dump_json(indent=2) + "\n")
    if os.getenv("DATABASE_URL"):
        engine = make_engine()
        with make_session_factory(engine).begin() as session:
            persist_audit(session, result.model_dump(mode="json"))
        engine.dispose()
    console.print(
        f"{repo_id}@{snap.revision}: {result.verdict} (source terms require evidence review)"
    )


@app.command()
def license_normalize(declaration: str):
    """Normalize a known identifier without promoting it to verified data evidence."""
    spdx, commercial, attribution, notes = normalize(declaration)
    console.print(
        json.dumps(
            {
                "input": declaration,
                "spdx": spdx,
                "commercial_use": commercial,
                "attribution_required": attribution,
                "notes": notes,
            },
            indent=2,
        )
    )


@app.command()
def keygen(path: Path = typer.Option(Path(".robotledger/signing-key.pem"))):
    """Create a local Ed25519 signing key pair."""
    generate_key(path)
    console.print(f"Created private key {path} (keep it secret) and public key {path}.pub")


@app.command()
def sign_manifest(
    manifest: Path,
    key: Path = typer.Option(Path(".robotledger/signing-key.pem")),
    out: Path | None = None,
):
    """Sign a JSON manifest; a signature is integrity evidence, not legal certification."""
    document = json.loads(manifest.read_text())
    result = sign(document, key)
    target = out or manifest.with_suffix(manifest.suffix + ".sig.json")
    target.write_text(json.dumps(result, indent=2) + "\n")
    console.print(f"Signature saved to {target}")


@app.command()
def verify_manifest(manifest: Path, signature: Path):
    """Verify a detached Ed25519 manifest signature."""
    ok = verify(json.loads(manifest.read_text()), json.loads(signature.read_text()))
    console.print("Signature valid" if ok else "Signature INVALID")
    if not ok:
        raise typer.Exit(1)


@app.command()
def report(audit_file: Path, out: Path = typer.Option(Path("reports/audit.md"))):
    """Render an audit JSON snapshot as a readable Markdown report."""
    data = json.loads(audit_file.read_text())
    d = data["dataset"]
    lines = [
        f"# Audit: {d['repo_id']}",
        "",
        f"- Revision: `{d.get('revision') or 'unresolved'}`",
        f"- Verdict: **{data['verdict']}**",
        f"- Access gated: `{d.get('gated')}`",
        f"- Observed: {d['observed_at']}",
        "",
        "## Findings",
        *[f"- {r}" for r in data.get("reasons", [])],
        "",
        "## Inventory",
        f"Files observed: {len(d.get('files', []))}",
        "",
        "This report records available metadata; it is not a legal determination.",
    ]
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    console.print(f"Wrote {out}")
