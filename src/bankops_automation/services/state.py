import sqlite3
from pathlib import Path

from bankops_automation.models import ProcessingSummary


class StateRepository:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_files (
                    checksum TEXT PRIMARY KEY,
                    source_file TEXT NOT NULL,
                    status TEXT NOT NULL,
                    processed_at TEXT NOT NULL,
                    manifest_path TEXT,
                    destination_path TEXT,
                    row_count INTEGER NOT NULL
                )
                """
            )

    def has_checksum(self, checksum: str) -> bool:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT checksum FROM processed_files WHERE checksum = ?",
                (checksum,),
            ).fetchone()
        return row is not None

    def save_summary(self, summary: ProcessingSummary) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT OR REPLACE INTO processed_files (
                    checksum,
                    source_file,
                    status,
                    processed_at,
                    manifest_path,
                    destination_path,
                    row_count
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    summary.checksum,
                    summary.source_file,
                    summary.status,
                    summary.processed_at.isoformat(),
                    summary.manifest_path,
                    summary.destination_path,
                    summary.row_count,
                ),
            )

