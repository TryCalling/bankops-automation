from pathlib import Path

from bankops_automation.config import Settings
from bankops_automation.services.notifier import TelegramNotifier
from bankops_automation.services.processor import AutomationProcessor
from bankops_automation.services.state import StateRepository


def build_processor(tmp_path: Path) -> AutomationProcessor:
    settings = Settings(
        input_dir=tmp_path / "input",
        output_dir=tmp_path / "output",
        archive_dir=tmp_path / "archive",
        reject_dir=tmp_path / "reject",
        state_db_path=tmp_path / "state.sqlite3",
    )
    settings.ensure_directories()
    state = StateRepository(settings.state_db_path)
    notifier = TelegramNotifier(settings)
    return AutomationProcessor(settings=settings, state=state, notifier=notifier)


def test_process_valid_file_moves_to_archive(tmp_path: Path) -> None:
    processor = build_processor(tmp_path)
    source = processor.settings.input_dir / "transactions.csv"
    source.write_text(
        "transaction_id,account_no,amount,currency,transaction_date,status\n"
        "TXN-1,123456,100.00,USD,2026-04-25,SUCCESS\n",
        encoding="utf-8",
    )

    summary = processor.process_file(source)

    assert summary.status == "processed"
    assert summary.row_count == 1
    assert summary.destination_path is not None
    assert Path(summary.destination_path).exists()
    assert source.exists() is False
    assert summary.manifest_path is not None
    assert Path(summary.manifest_path).exists()


def test_duplicate_checksum_is_skipped(tmp_path: Path) -> None:
    processor = build_processor(tmp_path)
    first = processor.settings.input_dir / "transactions-1.csv"
    second = processor.settings.input_dir / "transactions-2.csv"
    content = (
        "transaction_id,account_no,amount,currency,transaction_date,status\n"
        "TXN-1,123456,100.00,USD,2026-04-25,SUCCESS\n"
    )
    first.write_text(content, encoding="utf-8")
    second.write_text(content, encoding="utf-8")

    first_summary = processor.process_file(first)
    second_summary = processor.process_file(second)

    assert first_summary.status == "processed"
    assert second_summary.status == "skipped_duplicate"
    assert second.exists()


def test_invalid_file_moves_to_reject(tmp_path: Path) -> None:
    processor = build_processor(tmp_path)
    source = processor.settings.input_dir / "invalid.csv"
    source.write_text(
        "transaction_id,account_no,amount,currency,transaction_date,status\n"
        "TXN-1,123456,-100.00,US,2026-04-25,UNKNOWN\n",
        encoding="utf-8",
    )

    summary = processor.process_file(source)

    assert summary.status == "rejected"
    assert summary.errors
    assert summary.destination_path is not None
    assert Path(summary.destination_path).exists()
    assert summary.manifest_path is not None
    assert Path(summary.manifest_path).exists()
