from dataclasses import replace
from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate

from bancada_rtc.presentation.views.scenario_view import ScenarioView


def test_scenario_view_preserves_decimal_json_and_updates_selected_date(qtbot, scenario) -> None:
    scenario = replace(
        scenario,
        input_data={
            "dhFatoGerador": "2027-03-10T10:00:00-03:00",
            "itens": [{"baseCalculo": Decimal("100.00")}],
        },
    )
    view = ScenarioView()
    qtbot.addWidget(view)
    view.load_scenario(scenario)

    assert '"baseCalculo":100.00' in view.input_json.toPlainText()
    view.operation_date.setDate(QDate(2027, 3, 11))
    loaded, operation_date, data = view.edited_values()

    assert loaded is scenario
    assert operation_date == date(2027, 3, 11)
    assert data["dhFatoGerador"] == "2027-03-11T10:00:00-03:00"
    assert data["itens"][0]["baseCalculo"] == Decimal("100.00")
