from datetime import date
from decimal import Decimal

from bancada_rtc.application.scenario_service import ScenarioService


def test_duplicate_and_edit_leave_source_snapshot_unchanged(
    history_repository, scenario, simulation
) -> None:
    history_repository.save_completed(scenario, simulation)
    service = ScenarioService(history_repository)

    duplicate = service.duplicate(simulation.id)
    edited = service.edit(
        duplicate,
        date(2027, 3, 11),
        {"itens": [{"ncm": "10063021", "baseCalculo": Decimal("125.00")}]},
    )

    assert edited.id != scenario.id
    assert edited.source_simulation_id == simulation.id
    assert edited.operation_date == date(2027, 3, 11)
    assert edited.input_data["itens"][0]["baseCalculo"] == Decimal("125.00")
    assert history_repository.get_scenario(scenario.id) == scenario
    assert history_repository.get_simulation(simulation.id) == simulation
