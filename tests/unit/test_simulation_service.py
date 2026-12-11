from dataclasses import dataclass

import pytest

from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.domain.errors import EngineCallError
from bancada_rtc.domain.value_objects import AttemptState, CompletionState, EngineMetadata
from bancada_rtc.infrastructure.api_clients.http_engine_client import HttpEngineResult


@dataclass
class FakeClient:
    result: HttpEngineResult | None = None
    error: Exception | None = None
    calls: list[tuple] | None = None

    def simulate(self, operation_date, input_data):
        self.calls = (self.calls or []) + [(operation_date, input_data)]
        if self.error:
            raise self.error
        return self.result


class FakeRegistry:
    def __init__(self, client):
        self.client = client
        self.regimes = []

    def client_for(self, regime):
        self.regimes.append(regime)
        return self.client


class FakeRepository:
    def __init__(self, error=None):
        self.error = error
        self.saved = None

    def save_completed(self, scenario, simulation):
        if self.error:
            raise self.error
        self.saved = (scenario, simulation)


def _engine_result(verified=True):
    return HttpEngineResult(
        request_payload='{"request":true}',
        response_payload='{"result":true}',
        completion_state=CompletionState.COMPLETED,
        metadata=EngineMetadata(
            release="1.7.3",
            contract_version="1.7.3/OpenAPI-3.1.0",
            application_version="1.7.3",
            database_version="V0074",
            environment="offline",
            verified=verified,
        ),
    )


def test_execute_routes_by_regime_and_persists_verified_snapshot(scenario) -> None:
    client = FakeClient(result=_engine_result())
    registry = FakeRegistry(client)
    repository = FakeRepository()

    result = SimulationService(registry, repository).execute(scenario)

    assert registry.regimes == [scenario.regime]
    assert client.calls == [(scenario.operation_date, scenario.input_data)]
    assert repository.saved == (scenario, result)
    assert result.request_payload == '{"request":true}'
    assert result.response_payload == '{"result":true}'
    assert result.engine_release == "1.7.3"
    assert result.engine_database_version == "V0074"


def test_execute_rejects_unverified_engine_version_without_persisting(scenario) -> None:
    repository = FakeRepository()
    service = SimulationService(FakeRegistry(FakeClient(result=_engine_result(False))), repository)

    with pytest.raises(EngineCallError) as error:
        service.execute(scenario)

    assert error.value.state is AttemptState.CONTRACT_ERROR
    assert repository.saved is None


def test_execute_reports_atomic_persistence_failure(scenario) -> None:
    repository = FakeRepository(OSError("disk full"))
    service = SimulationService(FakeRegistry(FakeClient(result=_engine_result())), repository)

    with pytest.raises(EngineCallError) as error:
        service.execute(scenario)

    assert error.value.state is AttemptState.PERSISTENCE_ERROR
    assert repository.saved is None
