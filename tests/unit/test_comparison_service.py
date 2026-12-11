from dataclasses import replace
from decimal import Decimal
from uuid import uuid4

from bancada_rtc.application.comparison_service import ComparisonService


def test_comparison_reports_mapped_differences_and_unavailable_fields(
    history_repository, scenario, simulation
) -> None:
    left_simulation = replace(
        simulation,
        response_payload='{"total":{"vCBS":"12.00"},"extra":{"left":true}}',
    )
    right_scenario = replace(
        scenario,
        id=uuid4(),
        input_data={"itens": [{"ncm": "10063021", "baseCalculo": "200.00"}]},
    )
    right_simulation = replace(
        simulation,
        id=uuid4(),
        scenario_id=right_scenario.id,
        response_payload='{"total":{"vCBS":"13.00"},"extra":{"right":true}}',
    )
    history_repository.save_completed(scenario, left_simulation)
    history_repository.save_completed(right_scenario, right_simulation)

    result = ComparisonService(history_repository).compare(
        left_simulation.id,
        right_simulation.id,
        {"base": ("itens.0.baseCalculo", "itens.0.baseCalculo")},
        {"cbs": ("total.vCBS", "total.vCBS")},
    )

    assert result.input_differences == {"base": (Decimal("100.0001"), "200.00")}
    assert result.result_differences == {"cbs": ("12.00", "13.00")}
    assert "entrada.esquerda.itens[].ncm" in result.unavailable_fields
    assert "resultado.esquerda.extra.left" in result.unavailable_fields
