"""Immutable records used by simulation, history, and comparison workflows."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from typing import Any
from uuid import UUID

from bancada_rtc.domain.value_objects import CompletionState, Regime, require_date, require_utc


@dataclass(frozen=True, slots=True)
class Scenario:
    id: UUID
    source_simulation_id: UUID | None
    regime: Regime
    operation_date: date
    input_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.id, UUID):
            raise TypeError("Scenario.id deve ser UUID.")
        if self.source_simulation_id is not None and not isinstance(
            self.source_simulation_id, UUID
        ):
            raise TypeError("Scenario.source_simulation_id deve ser UUID ou None.")
        if not isinstance(self.regime, Regime):
            raise TypeError("Scenario.regime deve ser um regime reconhecido.")
        if not isinstance(self.input_data, dict):
            raise TypeError("Scenario.input_data deve ser um objeto JSON.")
        require_date(self.operation_date)
        object.__setattr__(self, "created_at", require_utc(self.created_at))
        object.__setattr__(self, "updated_at", require_utc(self.updated_at))


@dataclass(frozen=True, slots=True)
class Simulation:
    id: UUID
    scenario_id: UUID
    source_simulation_id: UUID | None
    regime: Regime
    operation_date: date
    executed_at: datetime
    engine_release: str
    engine_application_version: str | None
    engine_database_version: str | None
    engine_environment: str | None
    contract_version: str
    request_payload: str
    response_payload: str
    completion_state: CompletionState

    def __post_init__(self) -> None:
        for field_name in ("id", "scenario_id"):
            if not isinstance(getattr(self, field_name), UUID):
                raise TypeError(f"Simulation.{field_name} deve ser UUID.")
        if self.source_simulation_id is not None and not isinstance(
            self.source_simulation_id, UUID
        ):
            raise TypeError("Simulation.source_simulation_id deve ser UUID ou None.")
        if not isinstance(self.regime, Regime):
            raise TypeError("Simulation.regime deve ser um regime reconhecido.")
        if not isinstance(self.completion_state, CompletionState):
            raise TypeError("Simulation.completion_state deve ser um estado concluído.")
        require_date(self.operation_date)
        object.__setattr__(self, "executed_at", require_utc(self.executed_at))
        if not self.engine_release.strip():
            raise ValueError("A release verificada do motor é obrigatória.")
        if not self.contract_version.strip():
            raise ValueError("A versão do contrato é obrigatória.")


@dataclass(frozen=True, slots=True)
class Comparison:
    left_simulation_id: UUID
    right_simulation_id: UUID
    input_differences: dict[str, tuple[Any, Any]]
    result_differences: dict[str, tuple[Any, Any]]
    unavailable_fields: tuple[str, ...]
