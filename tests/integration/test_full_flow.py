import os
from dataclasses import replace
from datetime import UTC, date, datetime
from decimal import Decimal
from uuid import uuid4

import pytest

from bancada_rtc.application.comparison_service import ComparisonService
from bancada_rtc.application.engine_registry import ConfiguredEngineRegistry
from bancada_rtc.application.history_service import HistoryService
from bancada_rtc.application.scenario_service import ScenarioService
from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.models import Scenario
from bancada_rtc.domain.value_objects import CompletionState, Regime
from bancada_rtc.infrastructure.api_clients.regular_client import RegularClient
from bancada_rtc.infrastructure.api_clients.simples_client import SimplesClient
from bancada_rtc.infrastructure.persistence.history_repository import SQLiteHistoryRepository
from bancada_rtc.infrastructure.persistence.sqlite_connection import SQLiteConnectionFactory

pytestmark = pytest.mark.skipif(
    os.getenv("RTC_RUN_ENGINE_SMOKE") != "1",
    reason="Configure os motores locais e defina RTC_RUN_ENGINE_SMOKE=1 para smoke tests.",
)


def test_full_flow_simulates_reopens_duplicates_edits_and_compares(tmp_path) -> None:
    settings = AppSettings.from_environment()
    clients = {
        Regime.REGIME_REGULAR: RegularClient(settings.regular, settings.timeouts),
        Regime.SIMPLES_NACIONAL: SimplesClient(settings.simples, settings.timeouts),
    }
    connections = SQLiteConnectionFactory(tmp_path / "full-flow.sqlite3")
    connections.migrate()
    repository = SQLiteHistoryRepository(connections)
    service = SimulationService(ConfiguredEngineRegistry(settings, clients), repository)
    now = datetime.now(UTC)
    regular = Scenario(
        id=uuid4(),
        source_simulation_id=None,
        regime=Regime.REGIME_REGULAR,
        operation_date=date(2027, 3, 10),
        input_data={
            "id": "bancada-rtc-flow-regular-001",
            "versao": "1.0.0",
            "dhFatoGerador": "2027-03-10T10:00:00-03:00",
            "municipio": 4314902,
            "uf": "RS",
            "tpDoc": 55,
            "itens": [
                {
                    "numero": 1,
                    "ncm": "10063021",
                    "cst": "200",
                    "cClassTrib": "200003",
                    "baseCalculo": Decimal("100.00"),
                    "quantidade": 20,
                    "unidade": "KG",
                    "aliquotasNominais": {
                        "cbs": Decimal("8.8"),
                        "ibsEstadual": Decimal("0.05"),
                        "ibsMunicipal": Decimal("0.05"),
                    },
                }
            ],
        },
        created_at=now,
        updated_at=now,
    )
    simples = Scenario(
        id=uuid4(),
        source_simulation_id=None,
        regime=Regime.SIMPLES_NACIONAL,
        operation_date=date(2027, 3, 15),
        input_data={
            "id": "bancada-rtc-flow-simples-001",
            "versao": "3.0.0",
            "data": "2027-03-15",
            "tpDoc": "55",
            "CRT": "1",
            "aliquotasEfetivas": {
                "fatorR": True,
                "impedimentoSublimite": False,
                "anexoI": {"pCBSSN": "1.1612", "pIBSSN": "0.0129"},
            },
            "itens": [
                {
                    "numero": 1,
                    "cAtivSN": "01",
                    "cClassTrib": "000001",
                    "ncm": "22030000",
                    "baseCalculo": "1000.00",
                    "valorImpostoSeletivo": "0.00",
                }
            ],
        },
        created_at=now,
        updated_at=now,
    )
    try:
        regular_result = service.execute(regular)
        simples_result = service.execute(simples)

        reopened_repository = SQLiteHistoryRepository(
            SQLiteConnectionFactory(tmp_path / "full-flow.sqlite3")
        )
        history = HistoryService(reopened_repository)
        assert len(history.list_simulations()) == 2
        assert history.get_simulation(regular_result.id) == regular_result
        assert history.get_scenario(regular.id) == regular

        scenario_service = ScenarioService(reopened_repository)
        duplicate = scenario_service.duplicate(regular_result.id)
        edited = scenario_service.edit(
            duplicate,
            duplicate.operation_date,
            {
                **duplicate.input_data,
                "itens": [{**duplicate.input_data["itens"][0], "baseCalculo": Decimal("150.00")}],
            },
        )
        edited = replace(
            edited, input_data={**edited.input_data, "id": "bancada-rtc-flow-edit-001"}
        )
        reopened_repository.save_scenario(edited)
        edited_result = service.execute(edited)

        comparison = ComparisonService(reopened_repository).compare(
            regular_result.id,
            simples_result.id,
            {
                "ncm": ("itens.0.ncm", "itens.0.ncm"),
                "base": ("itens.0.baseCalculo", "itens.0.baseCalculo"),
            },
            {
                "IBS": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.vIBS",
                    "objetos.0.tribCalc.vIBSSN",
                ),
                "CBS": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.gCBS.vCBS",
                    "objetos.0.tribCalc.vCBSSN",
                ),
            },
        )
        edited_comparison = ComparisonService(reopened_repository).compare(
            regular_result.id,
            edited_result.id,
            {"base": ("itens.0.baseCalculo", "itens.0.baseCalculo")},
            {
                "base": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.vBC",
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.vBC",
                )
            },
        )
    finally:
        for client in clients.values():
            client.close()

    assert regular_result.completion_state is CompletionState.COMPLETED_WITH_WARNINGS
    assert simples_result.completion_state is CompletionState.COMPLETED
    assert edited_result.source_simulation_id == regular_result.id
    assert edited_result.request_payload != regular_result.request_payload
    assert history.get_scenario(regular.id) == regular
    assert "base" in comparison.input_differences
    assert edited_comparison.input_differences["base"] == (
        Decimal("100.00"),
        Decimal("150.00"),
    )
    assert edited_comparison.result_differences["base"] == ("100.00", "150.00")
