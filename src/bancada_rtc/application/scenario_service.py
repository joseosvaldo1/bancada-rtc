"""Scenario creation and duplication use cases."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, date, datetime
from typing import Any
from uuid import UUID, uuid4

from bancada_rtc.application.ports import HistoryRepository
from bancada_rtc.domain.errors import FieldIssue, InputValidationError
from bancada_rtc.domain.models import Scenario


class ScenarioService:
    def __init__(self, repository: HistoryRepository) -> None:
        self._repository = repository

    def duplicate(self, simulation_id: UUID) -> Scenario:
        simulation = self._repository.get_simulation(simulation_id)
        if simulation is None:
            raise LookupError("A simulação selecionada não existe no histórico.")
        source = self._repository.get_scenario(simulation.scenario_id)
        if source is None:
            raise LookupError("O cenário original da simulação não existe.")
        now = datetime.now(UTC)
        scenario = Scenario(
            id=uuid4(),
            source_simulation_id=simulation.id,
            regime=source.regime,
            operation_date=source.operation_date,
            input_data=dict(source.input_data),
            created_at=now,
            updated_at=now,
        )
        self._repository.save_scenario(scenario)
        return scenario

    @staticmethod
    def validate_input_data(input_data: dict[str, Any]) -> None:
        if not isinstance(input_data, dict) or not input_data:
            raise InputValidationError(
                [FieldIssue("input_data", "Informe os campos definidos pelo contrato do motor.")]
            )

    def edit(
        self, scenario: Scenario, operation_date: date, input_data: dict[str, Any]
    ) -> Scenario:
        self.validate_input_data(input_data)
        updated = replace(
            scenario,
            operation_date=operation_date,
            input_data=dict(input_data),
            updated_at=datetime.now(UTC),
        )
        self._repository.save_scenario(updated)
        return updated
