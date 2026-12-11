"""Validated local configuration; engine URLs never have inferred defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from ipaddress import ip_address
from pathlib import Path
from urllib.parse import urlsplit


@dataclass(frozen=True, slots=True)
class EngineSettings:
    base_url: str | None
    java_executable: Path | None
    jar_path: Path | None
    working_directory: Path | None

    @property
    def is_configured(self) -> bool:
        if not self.base_url:
            return False
        parsed = urlsplit(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username:
            return False
        if parsed.hostname.lower() == "localhost":
            return True
        try:
            return ip_address(parsed.hostname).is_loopback
        except ValueError:
            return False


@dataclass(frozen=True, slots=True)
class HttpTimeouts:
    connect_seconds: float = 3.0
    read_seconds: float = 30.0
    write_seconds: float = 10.0
    pool_seconds: float = 3.0

    def __post_init__(self) -> None:
        if (
            min(
                self.connect_seconds,
                self.read_seconds,
                self.write_seconds,
                self.pool_seconds,
            )
            <= 0
        ):
            raise ValueError("Todos os tempos limite HTTP devem ser positivos.")


@dataclass(frozen=True, slots=True)
class AppSettings:
    regular: EngineSettings
    simples: EngineSettings
    timeouts: HttpTimeouts

    @classmethod
    def from_environment(cls) -> AppSettings:
        return cls(
            regular=_engine_settings("RTC_REGULAR"),
            simples=_engine_settings("RTC_SIMPLES"),
            timeouts=HttpTimeouts(
                connect_seconds=float(os.getenv("RTC_HTTP_CONNECT_TIMEOUT", "3")),
                read_seconds=float(os.getenv("RTC_HTTP_READ_TIMEOUT", "30")),
                write_seconds=float(os.getenv("RTC_HTTP_WRITE_TIMEOUT", "10")),
                pool_seconds=float(os.getenv("RTC_HTTP_POOL_TIMEOUT", "3")),
            ),
        )


def _optional_path(name: str) -> Path | None:
    value = _environment_value(name)
    return Path(value).expanduser() if value else None


def _engine_settings(prefix: str) -> EngineSettings:
    return EngineSettings(
        base_url=_environment_value(f"{prefix}_BASE_URL"),
        java_executable=_optional_path(f"{prefix}_JAVA"),
        jar_path=_optional_path(f"{prefix}_JAR"),
        working_directory=_optional_path(f"{prefix}_WORKDIR"),
    )


def _environment_value(name: str) -> str | None:
    """Read process environment first, then persisted Windows user settings."""
    value = os.getenv(name)
    if value is not None or os.name != "nt":
        return value
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _ = winreg.QueryValueEx(key, name)
    except (ImportError, OSError):
        return None
    return str(value) if value else None
