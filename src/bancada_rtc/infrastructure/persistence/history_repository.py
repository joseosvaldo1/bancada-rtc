"""SQLite repository for editable scenarios and immutable completed simulations."""

from __future__ import annotations

import json
from datetime import date, datetime
from decimal import Decimal
from typing import Any
from uuid import UUID

from bancada_rtc.domain.models import Scenario, Simulation
from bancada_rtc.domain.value_objects import CompletionState, Regime
from bancada_rtc.infrastructure.persistence.sqlite_connection import SQLiteConnectionFactory


def _encode(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"), default=_json_default)


def _json_default(value: Any) -> Any:
    if isinstance(value, Decimal):
        return {"__bancada_decimal__": str(value)}
    raise TypeError(f"Tipo não serializável: {type(value).__name__}")


def _json_object_hook(value: dict[str, Any]) -> Any:
    if set(value) == {"__bancada_decimal__"}:
        return Decimal(value["__bancada_decimal__"])
    return value


def _datetime(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


class SQLiteHistoryRepository:
    def __init__(self, connections: SQLiteConnectionFactory) -> None:
        self._connections = connections

    def save_scenario(self, scenario: Scenario) -> None:
        with self._connections.connection() as connection:
            self._write_scenario(connection, scenario)

    def save_completed(self, scenario: Scenario, simulation: Simulation) -> None:
        """Persist a scenario and its completed result in one SQLite transaction."""
        with self._connections.connection() as connection:
            self._write_scenario(connection, scenario)
            self._write_simulation(connection, simulation)

    def get_scenario(self, scenario_id: UUID) -> Scenario | None:
        with self._connections.connection() as connection:
            row = connection.execute(
                "SELECT * FROM scenarios WHERE id = ?", (str(scenario_id),)
            ).fetchone()
        if row is None:
            return None
        return Scenario(
            id=UUID(row["id"]),
            source_simulation_id=UUID(row["source_simulation_id"])
            if row["source_simulation_id"]
            else None,
            regime=Regime(row["regime"]),
            operation_date=date.fromisoformat(row["operation_date"]),
            input_data=json.loads(
                row["input_data"], parse_float=Decimal, object_hook=_json_object_hook
            ),
            created_at=_datetime(row["created_at"]),
            updated_at=_datetime(row["updated_at"]),
        )

    def save_simulation(self, simulation: Simulation) -> None:
        with self._connections.connection() as connection:
            self._write_simulation(connection, simulation)

    @staticmethod
    def _write_scenario(connection: Any, scenario: Scenario) -> None:
        connection.execute(
            """INSERT INTO scenarios
            (id, source_simulation_id, regime, operation_date, input_data,
             created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET source_simulation_id=excluded.source_simulation_id,
                regime=excluded.regime, operation_date=excluded.operation_date,
                input_data=excluded.input_data, updated_at=excluded.updated_at""",
            (
                str(scenario.id),
                str(scenario.source_simulation_id) if scenario.source_simulation_id else None,
                scenario.regime.value,
                scenario.operation_date.isoformat(),
                _encode(scenario.input_data),
                scenario.created_at.isoformat().replace("+00:00", "Z"),
                scenario.updated_at.isoformat().replace("+00:00", "Z"),
            ),
        )

    @staticmethod
    def _write_simulation(connection: Any, simulation: Simulation) -> None:
        connection.execute(
            """INSERT INTO simulations
            (id, scenario_id, source_simulation_id, regime, operation_date, executed_at,
             engine_release, engine_application_version, engine_database_version,
             engine_environment, contract_version, request_payload, response_payload,
             completion_state)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                str(simulation.id),
                str(simulation.scenario_id),
                str(simulation.source_simulation_id) if simulation.source_simulation_id else None,
                simulation.regime.value,
                simulation.operation_date.isoformat(),
                simulation.executed_at.isoformat().replace("+00:00", "Z"),
                simulation.engine_release,
                simulation.engine_application_version,
                simulation.engine_database_version,
                simulation.engine_environment,
                simulation.contract_version,
                simulation.request_payload,
                simulation.response_payload,
                simulation.completion_state.value,
            ),
        )

    def get_simulation(self, simulation_id: UUID) -> Simulation | None:
        with self._connections.connection() as connection:
            row = connection.execute(
                "SELECT * FROM simulations WHERE id = ?", (str(simulation_id),)
            ).fetchone()
        return self._simulation_from_row(row) if row is not None else None

    def list_simulations(self) -> list[Simulation]:
        with self._connections.connection() as connection:
            rows = connection.execute(
                "SELECT * FROM simulations ORDER BY executed_at DESC, id"
            ).fetchall()
        return [self._simulation_from_row(row) for row in rows]

    @staticmethod
    def _simulation_from_row(row: Any) -> Simulation:
        return Simulation(
            id=UUID(row["id"]),
            scenario_id=UUID(row["scenario_id"]),
            source_simulation_id=UUID(row["source_simulation_id"])
            if row["source_simulation_id"]
            else None,
            regime=Regime(row["regime"]),
            operation_date=date.fromisoformat(row["operation_date"]),
            executed_at=_datetime(row["executed_at"]),
            engine_release=row["engine_release"],
            engine_application_version=row["engine_application_version"],
            engine_database_version=row["engine_database_version"],
            engine_environment=row["engine_environment"],
            contract_version=row["contract_version"],
            request_payload=row["request_payload"],
            response_payload=row["response_payload"],
            completion_state=CompletionState(row["completion_state"]),
        )
