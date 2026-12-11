"""Ports implemented by HTTP and SQLite adapters."""

from __future__ import annotations

from datetime import date
from typing import Any, Protocol
from uuid import UUID

from bancada_rtc.domain.models import Scenario, Simulation
from bancada_rtc.domain.value_objects import CompletionState, EngineMetadata, Regime


class EngineClient(Protocol):
    def verify_metadata(self) -> EngineMetadata: ...

    def simulate(self, operation_date: date, input_data: dict[str, Any]) -> EngineResult: ...


class ScenarioRepository(Protocol):
    def save_scenario(self, scenario: Scenario) -> None: ...

    def get_scenario(self, scenario_id: UUID) -> Scenario | None: ...


class HistoryRepository(ScenarioRepository, Protocol):
    def save_completed(self, scenario: Scenario, simulation: Simulation) -> None: ...

    def save_simulation(self, simulation: Simulation) -> None: ...

    def get_simulation(self, simulation_id: UUID) -> Simulation | None: ...

    def list_simulations(self) -> list[Simulation]: ...


class EngineResult(Protocol):
    @property
    def request_payload(self) -> str: ...

    @property
    def response_payload(self) -> str: ...

    @property
    def completion_state(self) -> CompletionState: ...

    @property
    def metadata(self) -> EngineMetadata: ...


class EngineRegistry(Protocol):
    def client_for(self, regime: Regime) -> EngineClient: ...
