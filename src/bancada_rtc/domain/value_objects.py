"""Validated value objects used by the RTC application."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import UTC, date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Any
from uuid import UUID


class Regime(StrEnum):
    REGIME_REGULAR = "REGIME_REGULAR"
    SIMPLES_NACIONAL = "SIMPLES_NACIONAL"


class CompletionState(StrEnum):
    COMPLETED = "COMPLETED"
    COMPLETED_WITH_WARNINGS = "COMPLETED_WITH_WARNINGS"


class AttemptState(StrEnum):
    RUNNING = "RUNNING"
    UNAVAILABLE = "UNAVAILABLE"
    TIMEOUT = "TIMEOUT"
    CONTRACT_ERROR = "CONTRACT_ERROR"
    ENGINE_REJECTED = "ENGINE_REJECTED"
    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"


@dataclass(frozen=True, slots=True)
class Money:
    amount: Decimal

    def __post_init__(self) -> None:
        if not isinstance(self.amount, Decimal):
            raise TypeError("Valores monetários devem usar Decimal.")
        if not self.amount.is_finite():
            raise ValueError("O valor monetário deve ser finito.")

    @classmethod
    def from_json_number(cls, value: str | int | Decimal) -> Money:
        if isinstance(value, float):
            raise TypeError("Valores monetários não podem passar por float.")
        return cls(Decimal(str(value)))


@dataclass(frozen=True, slots=True)
class EngineMetadata:
    release: str
    contract_version: str
    application_version: str | None = None
    database_version: str | None = None
    environment: str | None = None
    verified: bool = False

    def __post_init__(self) -> None:
        if not self.release.strip():
            raise ValueError("A release do motor deve ser informada.")
        if not self.contract_version.strip():
            raise ValueError("A versão do contrato deve ser informada.")


def require_utc(value: datetime) -> datetime:
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError("O instante precisa conter fuso horário.")
    return value.astimezone(UTC)


def require_date(value: date) -> date:
    if isinstance(value, datetime):
        raise TypeError("A data da operação não pode conter horário.")
    return value


def ensure_json_object(value: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise TypeError("Os dados do cenário devem ser um objeto JSON.")
    return value


def parse_json_object(document: str) -> dict[str, Any]:
    """Parse user-entered JSON while preserving decimal precision."""

    def reject_constant(value: str) -> None:
        raise ValueError(f"O JSON não aceita o valor {value}.")

    try:
        value = json.loads(document, parse_float=Decimal, parse_constant=reject_constant)
    except json.JSONDecodeError as error:
        raise ValueError(f"JSON inválido na linha {error.lineno}, coluna {error.colno}.") from error
    if not isinstance(value, dict):
        raise TypeError("Informe um objeto JSON para a operação.")
    _require_finite_decimals(value)
    return value


def _require_finite_decimals(value: Any) -> None:
    if isinstance(value, Decimal) and not value.is_finite():
        raise ValueError("Valores numéricos devem ser finitos.")
    if isinstance(value, dict):
        for item in value.values():
            _require_finite_decimals(item)
    elif isinstance(value, list):
        for item in value:
            _require_finite_decimals(item)


def ensure_uuid(value: UUID) -> UUID:
    if not isinstance(value, UUID):
        raise TypeError("O identificador deve ser UUID.")
    return value
