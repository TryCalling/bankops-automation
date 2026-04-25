# bankops-automation

Production-oriented Python automation package for transaction file validation, processing, archiving, and Telegram alerts.

## Why This Repository Exists

This project is designed to match real automation-engineering work that often appears in banking and operations teams:

- validate inbound transaction files
- prevent duplicate processing with checksum state tracking
- archive successful files and quarantine rejected ones
- generate machine-readable processing manifests
- send operational alerts to Telegram
- run safely from a CLI, CI pipeline, cron job, or container

## Features

- installable Python package with `pyproject.toml`
- `src/` layout based on modern Python packaging guidance
- Typer-based CLI
- Pydantic settings and data validation
- SQLite state store for idempotency
- HTTPX client for Telegram integrations
- Tenacity retry policy for alert delivery
- JSON logging for automation-friendly observability
- pytest test suite
- Ruff and mypy configuration
- GitHub Actions CI
- Docker image for containerized execution

## Package Layout

```text
.
|-- .env.example
|-- .github/workflows/ci.yml
|-- Dockerfile
|-- Makefile
|-- pyproject.toml
|-- src/bankops_automation
|   |-- cli.py
|   |-- config.py
|   |-- logging_config.py
|   |-- models.py
|   |-- services
|   |   |-- notifier.py
|   |   |-- processor.py
|   |   `-- state.py
|   `-- utils/hash.py
|-- tests
`-- examples
```

## Example Use Cases

- process branch transaction CSV files
- validate file structure before database loading
- generate manifest files for audit and troubleshooting
- notify support teams about success or rejection events
- run repeatable automation jobs from scheduling tools

## Quick Start

### Install locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

### Show configuration

```bash
bankops-automation show-config
```

### Validate a file

```bash
bankops-automation validate examples/input/transactions-valid.csv
```

### Process a single file

```bash
bankops-automation process-file examples/input/transactions-valid.csv
```

### Process an entire directory

```bash
bankops-automation process-dir
```

### Dry run mode

```bash
bankops-automation process-dir --dry-run
```

## CLI Commands

- `show-config`
- `validate PATH`
- `process-file PATH`
- `process-dir`

## Environment Variables

Configuration is loaded from environment variables or `.env`:

- `BANKOPS_INPUT_DIR`
- `BANKOPS_OUTPUT_DIR`
- `BANKOPS_ARCHIVE_DIR`
- `BANKOPS_REJECT_DIR`
- `BANKOPS_STATE_DB_PATH`
- `BANKOPS_LOG_LEVEL`
- `BANKOPS_HTTP_TIMEOUT`
- `BANKOPS_MAX_RETRY_ATTEMPTS`
- `BANKOPS_RETRY_WAIT_SECONDS`
- `BANKOPS_TELEGRAM_BOT_TOKEN`
- `BANKOPS_TELEGRAM_CHAT_ID`

See [`.env.example`](./.env.example).

## Processing Flow

```mermaid
flowchart LR
    A[Input CSV File] --> B[Checksum Check]
    B -->|Duplicate| C[Skip and Report]
    B -->|New File| D[CSV Schema Validation]
    D -->|Invalid| E[Reject File + Error Report]
    D -->|Valid| F[Build Summary Manifest]
    F --> G[Archive File]
    F --> H[Save SQLite State]
    F --> I[Send Telegram Alert]
```

## Input Schema

Expected CSV columns:

- `transaction_id`
- `account_no`
- `amount`
- `currency`
- `transaction_date`
- `status`

Accepted status values:

- `SUCCESS`
- `FAILED`
- `PENDING`

## Output Artifacts

For each processed or rejected file, the package writes a JSON manifest containing:

- source filename
- checksum
- row count
- status counts
- total amount
- processing timestamp
- archive/reject destination
- validation errors when present

## Quality Checks

```bash
ruff check .
mypy src
pytest
python -m build
```

## Docker

Build the image:

```bash
docker build -t bankops-automation:local .
```

Run the CLI:

```bash
docker run --rm bankops-automation:local bankops-automation show-config
```

## Sources Used

This repository layout and tool choices were guided by current official docs:

- PyPA packaging guidance for `pyproject.toml` and package structure
- Typer documentation for multi-command CLI apps
- Pydantic Settings documentation for env-based config
- HTTPX documentation for HTTP clients and timeouts
- Tenacity documentation for retry handling
- GitHub Actions docs for Python package build/test workflows

## Next Improvements

- add optional SFTP download support
- add Excel input adapters
- add Prometheus-friendly metrics output
- add package publishing workflow for PyPI

