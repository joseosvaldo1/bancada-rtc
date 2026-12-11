"""Short-lived SQLite connections and transactional schema migrations."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

from PySide6.QtCore import QStandardPaths


class SQLiteConnectionFactory:
    def __init__(self, database_path: Path | None = None) -> None:
        self._database_path = database_path

    @property
    def database_path(self) -> Path:
        if self._database_path is not None:
            return self._database_path
        data_directory = Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
        return data_directory / "history.sqlite3"

    def connect(self) -> sqlite3.Connection:
        path = self.database_path
        path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(path, timeout=10.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 10000")
        return connection

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        connection = self.connect()
        try:
            with connection:
                yield connection
        finally:
            connection.close()

    def migrate(self) -> None:
        migration_path = Path(__file__).with_name("migrations") / "001_initial_schema.sql"
        script = migration_path.read_text(encoding="utf-8")
        with self.connection() as connection:
            connection.executescript("BEGIN IMMEDIATE;\n" + script)
            connection.execute(
                "INSERT OR IGNORE INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                (1, datetime.now(UTC).isoformat().replace("+00:00", "Z")),
            )
