from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from bancada_rtc.domain.models import Scenario, Simulation
from bancada_rtc.domain.value_objects import CompletionState, Regime
from bancada_rtc.infrastructure.persistence.history_repository import SQLiteHistoryRepository
from bancada_rtc.infrastructure.persistence.sqlite_connection import SQLiteConnectionFactory


@pytest.fixture
def scenario() -> Scenario:
    now = datetime.now(UTC)
    return Scenario(
        id=uuid4(),
        source_simulation_id=None,
        regime=Regime.REGIME_REGULAR,
        operation_date=date(2027, 3, 10),
        input_data={"itens": [{"ncm": "10063021", "baseCalculo": Decimal("100.0001")}]},
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def simulation(scenario: Scenario) -> Simulation:
    return Simulation(
        id=uuid4(),
        scenario_id=scenario.id,
        source_simulation_id=None,
        regime=scenario.regime,
        operation_date=scenario.operation_date,
        executed_at=datetime.now(UTC),
        engine_release="1.7.3",
        engine_application_version="1.7.3",
        engine_database_version="V0074",
        engine_environment="offline",
        contract_version="1.7.3/OpenAPI-3.1.0",
        request_payload='{"id":"fixture"}',
        response_payload='{"objetos":[{"estadoItem":"CALCULADO"}]}',
        completion_state=CompletionState.COMPLETED,
    )


@pytest.fixture
def history_repository(tmp_path) -> SQLiteHistoryRepository:
    connections = SQLiteConnectionFactory(tmp_path / "history.sqlite3")
    connections.migrate()
    return SQLiteHistoryRepository(connections)
