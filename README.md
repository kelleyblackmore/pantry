# Pantry

Command-line inventory for household items and expiry dates.

## Setup

```bash
python3.15 -m venv .venv
.venv/bin/pip install -e ".[dev]"
pre-commit install --install-hooks
pre-commit install --hook-type commit-msg
```

On Windows, activate `.venv\Scripts\activate` and use `py -3.15`.

## Usage

```bash
pantry add milk --expires 2026-12-30
pantry list
pantry expiring --days 3
pantry remove milk
```

The inventory is stored in `~/.pantry/inventory.json`. Set `PANTRY_HOME` to
keep the file in another directory.

## Checks

```bash
pre-commit run --all-files
pytest
ruff check .
ruff format --check .
bandit -c pyproject.toml -r . -q
pip-audit -r requirements-dev.txt
```

The container image scan records unfixed Debian HIGH findings in
`.trivyignore` until 2027-03-27. Those CVEs have no published fix in
`python:3.15-slim`.

## Container

```bash
docker build -t pantry:local .
docker run --rm -v pantry-data:/data pantry:local list
```
