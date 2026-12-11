import sqlite3
from dataclasses import replace
from uuid import uuid4

import pytest

from bancada_rtc.infrastructure.persistence.history_repository import SQLiteHistoryRepository
from bancada_rtc.infrastructure.persistence.sqlite_connection import SQLiteConnectionFactory


def test_repository_reopens_exact_decimal_snapshots(tmp_path, scenario, simulation) -> None:
    database = tmp_path / "history.sqlite3"
    first = SQLiteHistoryRepository(SQLiteConnectionFactory(database))
    SQLiteConnectionFactory(database).migrate()

    first.save_completed(scenario, simulation)
    reopened = SQLiteHistoryRepository(SQLiteConnectionFactory(database))
    loaded_simulation = reopened.get_simulation(simulation.id)
    loaded_scenario = reopened.get_scenario(scenario.id)

    assert loaded_simulation == simulation
    assert loaded_scenario == scenario
    assert (
        loaded_scenario.input_data["itens"][0]["baseCalculo"]
        == scenario.input_data["itens"][0]["baseCalculo"]
    )


def test_repository_rolls_back_scenario_when_completed_simulation_insert_fails(
    history_repository, scenario, simulation
) -> None:
    invalid_simulation = replace(simulation, scenario_id=uuid4())

    with pytest.raises(sqlite3.IntegrityError):
        history_repository.save_completed(scenario, invalid_simulation)

    assert history_repository.get_scenario(scenario.id) is None
    assert history_repository.list_simulations() == []
