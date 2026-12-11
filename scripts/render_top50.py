import base64
import hashlib
import html
import json
import subprocess
import tempfile
from pathlib import Path

import rfc8785

report = Path("reports/top-50-lerobot-audit.json")
data = json.loads(report.read_text())
rows = data["datasets"]
file_count = sum(len(d["files"]) for d in rows)
summary = f"Repositories: {len(rows)} · source terms verified: {data.get('source_terms_resolved_count', 0)} · non-commercial blocked: {data.get('commercially_blocked_count', 0)} · clearance unknown: {data.get('commercial_eligibility_unknown_count', len(rows))} · complete/partial file inventories: {data.get('complete_file_inventories', 0)}/{data.get('partial_file_inventories', len(rows))} · observed file records: {file_count}"
md = [
    "# Top 50 LeRobot dataset audit",
    "",
    f"Observed: {data['observed_at']}",
    "",
    f"Query: `{data['query']}`",
    "",
    f"Ranking: {data['ranking_method']}",
    "",
    summary,
    "",
    f"> Scope: {data['coverage_note']} This is not rights clearance.",
    "",
    "| Rank | Dataset | Hub downloads (30d) | Hub licence declaration | Gated | Revision | Observed files | Commercial eligibility | Access |",
    "|---:|---|---:|---|---|---|---:|---|---|",
]
for d in rows:
    md.append(
        f"| {d['rank']} | [{d['repo_id']}]({d['card_url']}) | {d['downloads_30d'] if d['downloads_30d'] is not None else 'unknown'} | {d['hub_license_declaration'] or 'undeclared'} | {d['gated']} | `{d['revision']}` | {len(d['files'])}{'' if d.get('file_inventory_complete') else ' (partial)'} | {d.get('commercial_eligibility', 'UNKNOWN')} | {d.get('access_status', 'UNKNOWN')} |"
    )
md += [
    "",
    "## Interpretation",
    "",
    "Hub licence fields are repository declarations, not authoritative data terms. The rankings and download counts are a point-in-time observation. Each repository revision is immutable; rerun discovery to detect changes.",
    "",
    "## Evidence and method",
    "",
    f"- Discovery query: `{data['query']}`",
    f"- File inventory status: {data.get('complete_file_inventories', 0)} repositories complete, {data.get('partial_file_inventories', len(rows))} partial.",
    "- No repository code or dataset payload was downloaded or executed.",
    "- No source terms, episode mappings or eligibility findings were fabricated.",
    "- A non-commercial source finding blocks commercial use; unresolved sources remain UNKNOWN.",
    "",
]
Path("reports/top-50-lerobot-audit.md").write_text("\n".join(md))
rows_html = "".join(
    f"<tr><td>{d['rank']}</td><td><a href='{html.escape(d['card_url'])}'>{html.escape(d['repo_id'])}</a></td><td>{d['downloads_30d']}</td><td>{html.escape(str(d['hub_license_declaration'] or 'undeclared'))}</td><td>{'GATED' if d['gated'] else 'PUBLIC'}</td><td><code>{html.escape(str(d['revision']))}</code></td><td>{len(d['files'])}{'' if d.get('file_inventory_complete') else ' (partial)'}</td><td>{html.escape(d.get('commercial_eligibility', 'UNKNOWN'))}</td><td>{html.escape(d.get('access_status', 'UNKNOWN'))}</td></tr>"
    for d in rows
)
page = f"""<!doctype html><html lang=en><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>RobotLedger Top 50 LeRobot Audit</title><style>body{{font:15px system-ui;background:#0b1119;color:#e7edf2;max-width:1500px;margin:40px auto;padding:0 24px}}h1{{font-size:32px}}a{{color:#79d8af}}.notice{{padding:16px;border:1px solid #735d2d;background:#211c12;border-radius:8px;line-height:1.6}}.meta{{color:#9ba8b4;font:13px ui-monospace,monospace;overflow-wrap:anywhere}}table{{width:100%;border-collapse:collapse;margin-top:24px;font-size:13px}}th,td{{padding:10px;border-bottom:1px solid #28333e;text-align:left}}th{{color:#79d8af}}code{{font-size:11px}}@media(max-width:700px){{body{{margin:18px auto;padding:0 12px}}table{{font-size:11px}}th,td{{padding:7px 4px}}}}</style><h1>Top 50 LeRobot dataset audit</h1><p class=meta>Observed {html.escape(data["observed_at"])} · {len(rows)} repositories · {file_count} file records · {data.get("complete_file_inventories", 0)} complete inventories · {data.get("partial_file_inventories", len(rows))} partial inventories</p><div class=notice><strong>{html.escape(data["coverage_note"])}</strong><br>A Hub licence declaration is a repository declaration, not source-rights evidence. Source findings are tied to their supporting records below.</div><p class=meta>Query: {html.escape(data["query"])}<br>Ranking: {html.escape(data["ranking_method"])}</p><table><thead><tr><th>#</th><th>Dataset</th><th>Downloads</th><th>Hub declaration</th><th>Gated</th><th>Revision</th><th>Files observed</th><th>Commercial eligibility</th><th>Access</th></tr></thead><tbody>{rows_html}</tbody></table><h2>Method</h2><ul><li>File tree completeness is recorded per repository; partial inventories are not presented as complete.</li><li>No dataset payloads downloaded; no repository code executed.</li><li>Download counts are Hub-reported and time-sensitive.</li><li>This report is evidence of a metadata observation, not legal certification.</li></ul></html>"""
Path("reports/top-50-lerobot-audit.html").write_text(page)
evidence = {
    "observed_at": data["observed_at"],
    "query": data["query"],
    "datasets": [
        {
            "rank": d["rank"],
            "repo_id": d["repo_id"],
            "revision": d["revision"],
            "hub_metadata_url": d["hub_api_url"],
            "dataset_card_url": d["card_url"],
            "file_inventory_count": len(d["files"]),
            "file_inventory_complete": d.get("file_inventory_complete", False),
            "file_inventory_error": d.get("file_inventory_error"),
            "verdict": d.get("verdict"),
            "commercial_eligibility": d.get("commercial_eligibility"),
            "access_status": d.get("access_status"),
            "evidence": [
                {
                    "authority": "REPOSITORY_METADATA",
                    "scope": "UNKNOWN",
                    "url": d["hub_api_url"],
                    "supports": "Hub metadata, revision and declaration only; does not establish source licence or lineage",
                },
                *d.get("evidence", []),
            ],
        }
        for d in rows
    ],
}
Path("reports/top-50-evidence-index.json").write_text(json.dumps(evidence, indent=2) + "\n")
key = Path(".robotledger/top50-ed25519.pem")
key.parent.mkdir(exist_ok=True)
if not key.exists():
    subprocess.run(["openssl", "genpkey", "-algorithm", "ED25519", "-out", str(key)], check=True)
key.chmod(0o600)
canonical = rfc8785.dumps(data)
with tempfile.TemporaryDirectory(prefix="robotledger-") as temporary_directory:
    tmp = Path(temporary_directory) / "top-50-canonical.json"
    tmp.write_bytes(canonical)
    sig = subprocess.check_output(
        ["openssl", "pkeyutl", "-sign", "-rawin", "-inkey", str(key), "-in", str(tmp)]
    )
pub_der = subprocess.check_output(
    ["openssl", "pkey", "-in", str(key), "-pubout", "-outform", "DER"]
)
bundle = {
    "algorithm": "Ed25519",
    "canonicalization": "RFC 8785 JSON Canonicalization Scheme",
    "public_key": base64.b64encode(pub_der[-32:]).decode(),
    "signature": base64.b64encode(sig).decode(),
    "document_sha256": hashlib.sha256(canonical).hexdigest(),
    "note": "Integrity signature over report JSON; not legal certification.",
}
Path("reports/top-50-lerobot-audit.sig").write_text(json.dumps(bundle, indent=2) + "\n")
print(
    f"Rendered {len(rows)} rows; {file_count} file records, {data.get('complete_file_inventories', 0)} complete inventories."
)
