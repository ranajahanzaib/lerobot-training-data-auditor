# RobotLedger

**Know your training data before you train.** RobotLedger is an open-source licensing and provenance auditor for robotics datasets. It separates repository declarations from source evidence and returns `UNKNOWN` when evidence does not support a decision.

![RobotLedger Dashboard Overview](docs/screenshots/overview.png)

## Why RobotLedger

Robotics datasets on public hubs frequently aggregate episodes, annotations, and media from multiple upstream sources. Hub licence tags alone are repository declarations rather than verified source rights. RobotLedger snapshots immutable revisions, distinguishes publisher/source-issued evidence from repository metadata, and defaults conservatively to `UNKNOWN` (or `NC_BLOCKED` / `GATED`) until qualifying evidence is verified.

## Capabilities

- **Hub discovery & revision pinning**: Discover LeRobot-tagged Hugging Face datasets and record immutable revisions and repository metadata.
- **Metadata-only inspection**: Inspect Hub file-tree metadata without running repository code or downloading training data payloads.
- **Conservative licence & policy evaluation**: Normalize a bounded set of licence identifiers and evaluate supplied source evidence conservatively.
- **Provenance, episode & acquisition helpers**: Traverse evidence-backed provenance edges, inspect local LeRobot v2/v3 episode metadata, and plan physical files from explicit selections.
- **Persistence, API & manifest signing**: Persist audit snapshots with SQLAlchemy and Alembic, expose read-only FastAPI routes, and create or verify detached Ed25519 signatures.
- **Interactive audit dashboard**: Explore the checked-in top-50 audit snapshot in a responsive React dashboard.

> **Current scope:** These components are not yet connected into a complete automated audit workflow. The top-50 report records one revision-pinned source-term finding (`NC_BLOCKED`); 49 repositories remain `UNKNOWN`. All 50 file inventories are incomplete, and episode-source mappings are not verified. The API has no authentication or authorization and is intended for local development. See [limitations](docs/limitations.md) for details.

## Dashboard & Visual Walkthrough

### Search & Policy Filtering

Filter the catalog by repository name, publisher, or Hub licence tag, or isolate `GATED` datasets. Verified non-commercial restrictions surface as `NC_BLOCKED` alongside links to publisher terms.

![Dataset search and policy filtering](docs/screenshots/dataset-filter.png)

### Audit Guarantees & Methodology

The dashboard pairs catalog observations with explicit policy boundaries: Hub tags are treated as declarations, unresolved lineage is never guessed, and only metadata trees are inventoried.

![Audit guarantees and methodology](docs/screenshots/evidence-methodology.png)

## Requirements

- Python 3.11 or newer and [uv](https://docs.astral.sh/uv/)
- Node.js and [pnpm](https://pnpm.io/)

## Install and Run

```bash
make setup
make dev
```

The dashboard starts at `http://localhost:3000` (or the next available port if 3000 is in use).

To run PostgreSQL and the API locally, copy `.env.example` to `.env`, set `POSTGRES_PASSWORD` to a strong URL-safe local value, and start the services:

```bash
docker compose up --build
```

The API is available at `http://localhost:8000`. Both service ports are bound to localhost.

## CLI Usage

Discover current Hub metadata, audit a repository snapshot, normalize licence identifiers, and render a Markdown report:

```bash
robotledger discover --limit 50 --out reports/discovery.json
robotledger audit lerobot/aloha_sim_insertion_human --out reports/audit.json
robotledger report reports/audit.json --out reports/audit.md
robotledger license-normalize "cc-by-nc-4.0"
```

Example output from `robotledger license-normalize "cc-by-nc-4.0"`:

```json
{
  "input": "cc-by-nc-4.0",
  "spdx": "CC-BY-NC-4.0",
  "commercial_use": false,
  "attribution_required": true,
  "notes": ["NON_COMMERCIAL_RESTRICTION"]
}
```

Discovery uses the Hub's reported download ranking at execution time and records the query and observation timestamp. Repository declarations alone do not establish data rights, so an audit without qualifying source evidence remains `UNKNOWN`. Public metadata does not require a token. Set `HF_TOKEN` only for account-authorized operations; RobotLedger does not accept agreements or bypass gated access.

## Sign Manifests

```bash
robotledger keygen
robotledger sign-manifest examples/training-manifest.json
robotledger verify-manifest examples/training-manifest.json examples/training-manifest.json.sig.json
```

Keep private keys outside the repository. A signature proves integrity under its public key; it does not prove legal compliance or signer identity. See [manifest and signing](docs/manifest-specification.md).

## Read-Only API

The FastAPI service (`apps/api/main.py`) exposes read-only endpoints over persisted audit snapshots:

- `GET /health` — liveness check (`{"status": "ok"}`)
- `GET /ready` — database readiness check (`{"status": "ready"}`)
- `GET /api/v1/overview` — dataset count, audit count, and verdict breakdown
- `GET /api/v1/datasets` — cursor-paginated dataset list
- `GET /api/v1/datasets/{repo_id}/revisions` — observed revisions for a dataset
- `GET /api/v1/audits` — cursor-paginated audit runs (supports `?repo_id=...`)

## Development Checks

```bash
make test
make lint
make build
```

See [architecture](docs/architecture.md), [licence resolution](docs/licence-resolution.md), [policy](docs/policy-engine.md), [security](docs/security.md), and [contributing](CONTRIBUTING.md). RobotLedger source code is distributed under the [MIT License](LICENSE). Included third-party material has separate terms listed in [Third-party notices](THIRD_PARTY_NOTICES.md).

## License & Custom Work

[![Hire me](https://img.shields.io/badge/Open%20to%20work-work%40withrana.com-brightgreen)](mailto:work@withrana.com) [![LinkedIn](https://img.shields.io/badge/LinkedIn-workwithrana-0A66C2?style=flat&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/workwithrana)
[![Upwork](https://img.shields.io/badge/Upwork-Hire%20Me-14A800?style=flat&logo=upwork&logoColor=white)](https://www.upwork.com/freelancers/~01bbcf6edb91a8df5f)
[![Contra](https://img.shields.io/badge/Contra-Hire%20Me-000000?style=flat)](https://contra.com/ranajahanzaib/)

**License:** MIT, see [LICENSE](LICENSE). Free for personal, academic, and commercial use.

**Author:** Rana Jahanzaib

**Need this built for your stack?** Email me what you're working on: work@withrana.com
