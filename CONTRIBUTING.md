# Contributing

Contributions to RobotLedger are welcome. Issues and pull requests should describe the problem, the change, and relevant evidence or limitations.

## Development setup

Requirements: Python 3.11 or newer, [uv](https://docs.astral.sh/uv/), Node.js, and [pnpm](https://pnpm.io/).

```bash
git clone https://github.com/ranajahanzaib/lerobot-training-data-auditor.git
cd lerobot-training-data-auditor
make setup
```

## Checks

Run the checks relevant to a change before opening a pull request:

```bash
make test
make lint
make build
```

Changes to policy, source evidence, provenance, or reports should include tests and preserve the conservative `UNKNOWN` result when evidence is incomplete. Do not add credentials, private signing keys, gated dataset contents, or unsupported rights claims to the repository.

Open an issue for bugs or feature proposals. Pull requests should link a related issue when one exists and summarize validation results.
