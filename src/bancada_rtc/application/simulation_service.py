"""Orchestrates simulations while delegating all tax calculations to official engines."""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from bancada_rtc.application.ports import EngineRegistry, HistoryRepository
from bancada_rtc.domain.errors import EngineCallError
from bancada_rtc.domain.models import Scenario, Simulation
from bancada_rtc.domain.value_objects import AttemptState, Regime


class SimulationService:
    def __init__(self, engines: EngineRegistry, repository: HistoryRepository) -> None:
        self._engines = engines
        self._repository = repository

    def execute(self, scenario: Scenario) -> Simulation:
        client = self._engines.client_for(scenario.regime)
        result = client.simulate(scenario.operation_date, scenario.input_data)
        metadata = result.metadata
        if not metadata.verified:
            raise EngineCallError(
                "Não é possível registrar simulação sem versão verificada do motor.",
                AttemptState.CONTRACT_ERROR,
            )
        if not isinstance(scenario.regime, Regime):
            raise ValueError("O regime do cenário não é suportado.")
        simulation = Simulation(
            id=uuid4(),
            scenario_id=scenario.id,
            source_simulation_id=scenario.source_simulation_id,
            regime=scenario.regime,
            operation_date=scenario.operation_date,
            executed_at=datetime.now(UTC),
            engine_release=metadata.release,
            engine_application_version=metadata.application_version,
            engine_database_version=metadata.database_version,
            engine_environment=metadata.environment,
            contract_version=metadata.contract_version,
            request_payload=result.request_payload,
            response_payload=result.response_payload,
            completion_state=result.completion_state,
        )
        try:
            self._repository.save_completed(scenario, simulation)
        except Exception as error:
            raise EngineCallError(
                "O resultado chegou do motor, mas não foi salvo no histórico.",
                AttemptState.PERSISTENCE_ERROR,
            ) from error
        return simulation
