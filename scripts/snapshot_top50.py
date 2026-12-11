"""Capture Hub metadata only; never downloads dataset payloads or executes remote content."""

import itertools
import json
import os
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from huggingface_hub import HfApi
from huggingface_hub.hf_api import RepoFile

API = "https://huggingface.co/api/datasets"
HEADERS = {"User-Agent": "RobotLedger/0.1 (metadata audit; no dataset payload downloads)"}
MAX_TREE_ENTRIES = 1000


def fetch(url, attempts=4):
    for i in range(attempts):
        try:
            with urlopen(Request(url, headers=HEADERS), timeout=20) as r:
                return json.loads(r.read())
        except HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == attempts - 1:
                raise
        except (URLError, TimeoutError):
            if i == attempts - 1:
                raise
        time.sleep(min(2**i, 8))


def files(repo, rev):
    """Capture a bounded recursive tree page; state explicitly when the cap truncates it."""
    api = HfApi(token=os.getenv("HF_TOKEN"))
    entries = list(
        itertools.islice(
            api.list_repo_tree(
                repo, recursive=True, expand=False, revision=rev, repo_type="dataset"
            ),
            MAX_TREE_ENTRIES + 1,
        )
    )
    truncated = len(entries) > MAX_TREE_ENTRIES
    entries = entries[:MAX_TREE_ENTRIES]
    output = [
        {
            "path": entry.path,
            "size_bytes": getattr(entry, "size", None),
            "type": "file",
            "oid": getattr(entry, "blob_id", None),
        }
        for entry in entries
        if isinstance(entry, RepoFile)
    ]
    return {"files": output, "entries_scanned": len(entries), "complete": not truncated}


def main():
    query = f"{API}?filter=lerobot&sort=downloads&direction=-1&limit=50&full=true"
    rows = fetch(query)
    observed = datetime.now(UTC).isoformat()
    done = {}
    errors = {}
    with ThreadPoolExecutor(max_workers=2) as pool:
        fs = {pool.submit(files, x["id"], x.get("sha") or "main"): x["id"] for x in rows}
        for future in as_completed(fs):
            repo = fs[future]
            try:
                done[repo] = future.result()
            except Exception as exc:  # noqa: BLE001 - isolate failures per repository and preserve them in output
                errors[repo] = f"{type(exc).__name__}: {exc}"
    datasets = []
    for rank, x in enumerate(rows, 1):
        inventory = done.get(x["id"], {})
        datasets.append(
            {
                "rank": rank,
                "repo_id": x["id"],
                "publisher": x.get("author"),
                "revision": x.get("sha"),
                "created_at": x.get("createdAt"),
                "modified_at": x.get("lastModified"),
                "downloads_30d": x.get("downloads"),
                "download_window": "Hub reported downloads; API current reporting window (30 days)",
                "likes": x.get("likes"),
                "hub_license_declaration": (x.get("cardData") or {}).get("license"),
                "gated": x.get("gated"),
                "tags": x.get("tags", []),
                "files": inventory.get("files", []),
                "file_inventory_entries_scanned": inventory.get("entries_scanned", 0),
                "file_inventory_complete": inventory.get("complete", False),
                "file_inventory_error": errors.get(x["id"]),
                "card_url": f"https://huggingface.co/datasets/{x['id']}",
                "hub_api_url": f"{API}/{x['id']}/revision/{x.get('sha') or 'main'}",
            }
        )
    out = {
        "product": "RobotLedger",
        "title": "Top 50 LeRobot-tagged Hugging Face dataset metadata audit",
        "query": query,
        "ranking_method": "Hugging Face dataset API filter=lerobot, sort=downloads descending; API-reported download window; returned rank order",
        "observed_at": observed,
        "count": len(datasets),
        "source_terms_resolved": False,
        "coverage_note": f"Hub metadata and file inventory only. No source-term evaluation has run yet. File trees are capped at {MAX_TREE_ENTRIES} entries per repository; completeness is recorded per repository.",
        "datasets": datasets,
    }
    Path("reports").mkdir(exist_ok=True)
    Path("reports/top-50-lerobot-audit.json").write_text(
        json.dumps(out, indent=2, ensure_ascii=False) + "\n"
    )
    return out


if __name__ == "__main__":
    main()
