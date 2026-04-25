import csv
import json
import logging
import shutil
from collections.abc import Iterable
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from pydantic import ValidationError

from bankops_automation.config import Settings
from bankops_automation.models import ProcessingStatus, ProcessingSummary, TransactionRecord
from bankops_automation.services.notifier import TelegramNotifier
from bankops_automation.services.state import StateRepository
from bankops_automation.utils.hash import sha256_for_file


class FileValidationError(Exception):
    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("; ".join(errors))


class AutomationProcessor:
    required_columns = (
        "transaction_id",
        "account_no",
        "amount",
        "currency",
        "transaction_date",
        "status",
    )

    def __init__(
        self,
        settings: Settings,
        state: StateRepository,
        notifier: TelegramNotifier,
    ) -> None:
        self.settings = settings
        self.state = state
        self.notifier = notifier
        self.logger = logging.getLogger(__name__)

    def validate_file(self, file_path: Path) -> ProcessingSummary:
        if not file_path.exists():
            return ProcessingSummary(
                source_file=file_path.name,
                checksum="unavailable",
                status="rejected",
                errors=[f"file not found: {file_path}"],
            )
        checksum = sha256_for_file(file_path)
        records = self._load_records(file_path)
        return self._build_summary(
            source_file=file_path.name,
            checksum=checksum,
            status="validated",
            records=records,
        )

    def process_file(self, file_path: Path, dry_run: bool = False) -> ProcessingSummary:
        file_path = file_path.resolve()

        if not file_path.exists():
            return ProcessingSummary(
                source_file=file_path.name,
                checksum="unavailable",
                status="rejected",
                errors=[f"file not found: {file_path}"],
            )

        checksum = sha256_for_file(file_path)

        if self.state.has_checksum(checksum):
            return ProcessingSummary(
                source_file=file_path.name,
                checksum=checksum,
                status="skipped_duplicate",
                errors=["file checksum already processed"],
            )

        try:
            records = self._load_records(file_path)
            summary = self._build_summary(
                source_file=file_path.name,
                checksum=checksum,
                status="processed",
                records=records,
            )
            manifest_path = self._write_manifest(summary, suffix="processed")
            summary.manifest_path = str(manifest_path)

            if not dry_run:
                destination = self._move_file(file_path, self.settings.archive_dir)
                summary.destination_path = str(destination)
                self.state.save_summary(summary)
                self.notifier.send_processing_summary(summary)
            return summary
        except FileValidationError as exc:
            summary = ProcessingSummary(
                source_file=file_path.name,
                checksum=checksum,
                status="rejected",
                errors=exc.errors,
            )
            manifest_path = self._write_manifest(summary, suffix="rejected")
            summary.manifest_path = str(manifest_path)

            if not dry_run:
                destination = self._move_file(file_path, self.settings.reject_dir)
                summary.destination_path = str(destination)
                self.state.save_summary(summary)
                self.notifier.send_processing_summary(summary)
            return summary

    def process_directory(self, pattern: str, dry_run: bool = False) -> list[ProcessingSummary]:
        files = sorted(self.settings.input_dir.glob(pattern))
        return [self.process_file(path, dry_run=dry_run) for path in files]

    def _load_records(self, file_path: Path) -> list[TransactionRecord]:
        if not file_path.exists():
            raise FileValidationError([f"file not found: {file_path}"])

        with file_path.open("r", encoding="utf-8", newline="") as csv_file:
            reader = csv.DictReader(csv_file)
            if reader.fieldnames is None:
                raise FileValidationError(["CSV header row is missing"])
            missing_columns = [
                column for column in self.required_columns if column not in reader.fieldnames
            ]
            if missing_columns:
                raise FileValidationError([f"missing columns: {', '.join(missing_columns)}"])

            records: list[TransactionRecord] = []
            errors: list[str] = []

            for line_number, row in enumerate(reader, start=2):
                try:
                    normalized_row = {key: (value or "").strip() for key, value in row.items()}
                    record = TransactionRecord.model_validate(normalized_row)
                    records.append(record)
                except ValidationError as exc:
                    for item in exc.errors():
                        location = ".".join(str(part) for part in item["loc"])
                        errors.append(f"line {line_number}: {location} - {item['msg']}")

            if errors:
                raise FileValidationError(errors)
            if not records:
                raise FileValidationError(["CSV file contains no data rows"])
            return records

    def _build_summary(
        self,
        source_file: str,
        checksum: str,
        status: ProcessingStatus,
        records: Iterable[TransactionRecord] | None = None,
    ) -> ProcessingSummary:
        record_list = list(records or [])
        success_count = sum(1 for item in record_list if item.status == "SUCCESS")
        failed_count = sum(1 for item in record_list if item.status == "FAILED")
        pending_count = sum(1 for item in record_list if item.status == "PENDING")
        total_amount = sum((item.amount for item in record_list), start=Decimal("0"))

        return ProcessingSummary(
            source_file=source_file,
            checksum=checksum,
            status=status,
            row_count=len(record_list),
            success_count=success_count,
            failed_count=failed_count,
            pending_count=pending_count,
            total_amount=total_amount,
        )

    def _write_manifest(self, summary: ProcessingSummary, suffix: str) -> Path:
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        manifest_name = f"{Path(summary.source_file).stem}-{suffix}-{timestamp}.json"
        manifest_path = self.settings.output_dir / manifest_name
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        with manifest_path.open("w", encoding="utf-8") as handle:
            json.dump(summary.model_dump(mode="json"), handle, indent=2, sort_keys=True)
        return manifest_path

    def _move_file(self, source_path: Path, destination_dir: Path) -> Path:
        timestamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
        destination_path = destination_dir / f"{timestamp}-{source_path.name}"
        destination_dir.mkdir(parents=True, exist_ok=True)
        shutil.move(str(source_path), destination_path)
        return destination_path
