"""History queries for completed simulations."""

from __future__ import annotations

from uuid import UUID

from bancada_rtc.application.ports import HistoryRepository
from bancada_rtc.domain.models import Scenario, Simulation


class HistoryService:
    def __init__(self, repository: HistoryRepository) -> None:
        self._repository = repository

    def list_simulations(self) -> list[Simulation]:
        return self._repository.list_simulations()

    def get_simulation(self, simulation_id: UUID) -> Simulation | None:
        return self._repository.get_simulation(simulation_id)

    def get_scenario(self, scenario_id: UUID) -> Scenario | None:
        return self._repository.get_scenario(scenario_id)
