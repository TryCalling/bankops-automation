import json
from pathlib import Path

import typer

from bankops_automation.config import Settings
from bankops_automation.logging_config import configure_logging
from bankops_automation.services.notifier import TelegramNotifier
from bankops_automation.services.processor import AutomationProcessor
from bankops_automation.services.state import StateRepository

app = typer.Typer(help="Banking-oriented automation CLI for file processing and alerts.")


def build_processor() -> AutomationProcessor:
    settings = Settings()
    settings.ensure_directories()
    configure_logging(settings.log_level)
    state = StateRepository(settings.state_db_path)
    notifier = TelegramNotifier(settings)
    return AutomationProcessor(settings=settings, state=state, notifier=notifier)


def print_summary(summary: object) -> None:
    typer.echo(json.dumps(summary, indent=2, sort_keys=True, default=str))


@app.command("show-config")
def show_config() -> None:
    settings = Settings()
    print_summary(settings.model_dump(mode="json"))


@app.command("validate")
def validate(file_path: Path) -> None:
    processor = build_processor()
    summary = processor.validate_file(file_path)
    print_summary(summary.model_dump(mode="json"))
    if summary.errors:
        raise typer.Exit(code=1)


@app.command("process-file")
def process_file(
    file_path: Path,
    dry_run: bool = typer.Option(
        False,
        help="Validate and summarize without moving files or saving state.",
    ),
) -> None:
    processor = build_processor()
    summary = processor.process_file(file_path, dry_run=dry_run)
    print_summary(summary.model_dump(mode="json"))
    if summary.status == "rejected":
        raise typer.Exit(code=1)


@app.command("process-dir")
def process_dir(
    pattern: str = typer.Option("*.csv", help="Glob pattern to match input files."),
    dry_run: bool = typer.Option(
        False,
        help="Validate and summarize without moving files or saving state.",
    ),
) -> None:
    processor = build_processor()
    summaries = [
        summary.model_dump(mode="json")
        for summary in processor.process_directory(pattern, dry_run=dry_run)
    ]
    print_summary(summaries)
    if any(item["status"] == "rejected" for item in summaries):
        raise typer.Exit(code=1)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
