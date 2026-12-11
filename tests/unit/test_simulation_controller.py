from datetime import UTC, datetime
from decimal import Decimal
from threading import Event
from uuid import uuid4

from PySide6.QtCore import QThreadPool
from PySide6.QtWidgets import QLabel

from bancada_rtc.domain.errors import FiscalRejectionError
from bancada_rtc.domain.models import Simulation
from bancada_rtc.domain.value_objects import CompletionState
from bancada_rtc.presentation.controllers.simulation_controller import SimulationController
from bancada_rtc.presentation.views.result_view import ResultView
from bancada_rtc.presentation.views.simulation_view import SimulationView


class FakeSimulationService:
    def __init__(self, error=None, entered=None, release=None):
        self.error = error
        self.entered = entered
        self.release = release
        self.scenario = None

    def execute(self, scenario):
        self.scenario = scenario
        if self.entered:
            self.entered.set()
        if self.release:
            self.release.wait(2)
        if self.error:
            raise self.error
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
            request_payload="{}",
            response_payload='{"objects": []}',
            completion_state=CompletionState.COMPLETED,
        )


def _setup(qtbot, service):
    view = SimulationView(configured=True)
    result = ResultView()
    pool = QThreadPool()
    controller = SimulationController(view, result, service, pool)
    qtbot.addWidget(view)
    qtbot.addWidget(result)
    return view, result, pool, controller


def test_controller_parses_decimal_and_displays_completed_metadata(qtbot) -> None:
    service = FakeSimulationService()
    view, result, _pool, controller = _setup(qtbot, service)
    view.fill_example()
    view.operation_date.setDate(view.operation_date.date().fromString("2027-03-10", "yyyy-MM-dd"))
    view.regular_fields["baseCalculo"].setText("12345678901234567890,123456789")

    controller.start_simulation()
    qtbot.waitUntil(lambda: controller._active_worker is None)

    assert service.scenario.input_data["itens"][0]["baseCalculo"] == Decimal(
        "12345678901234567890.123456789"
    )
    assert "Simulação concluída" in result.state.text()
    assert any(label.text() == "V0074" for label in result.findChildren(QLabel))


def test_controller_reports_missing_form_field(qtbot) -> None:
    service = FakeSimulationService()
    view, result, _pool, controller = _setup(qtbot, service)
    view.regular_fields["ncm"].clear()

    controller.start_simulation()

    assert service.scenario is None
    assert not view.regular_fields["ncm"].text()
    assert result.state.text() == "Dados inválidos"


def test_controller_distinguishes_fiscal_rejection(qtbot) -> None:
    service = FakeSimulationService(error=FiscalRejectionError("NCM incompatível"))
    view, result, _pool, controller = _setup(qtbot, service)
    view.fill_example()

    controller.start_simulation()
    qtbot.waitUntil(lambda: controller._active_worker is None)

    assert result.state.text() == "Rejeição fiscal"
    assert "NCM incompatível" in result.details.toPlainText()


def test_controller_blocks_duplicate_submission_until_worker_finishes(qtbot) -> None:
    entered = Event()
    release = Event()
    service = FakeSimulationService(entered=entered, release=release)
    view, _result, _pool, controller = _setup(qtbot, service)
    view.fill_example()

    controller.start_simulation()
    qtbot.waitUntil(entered.is_set)
    assert not view.simulate_button.isEnabled()

    controller.start_simulation()
    release.set()
    qtbot.waitUntil(lambda: controller._active_worker is None)

    assert service.scenario is not None
