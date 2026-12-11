"""Coordinates the simulation form and worker lifecycle."""

from __future__ import annotations

from dataclasses import replace
from datetime import UTC, datetime
from uuid import uuid4

from PySide6.QtCore import QDate, QObject, QThreadPool, Signal

from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.domain.errors import EngineCallError, FiscalRejectionError, InputValidationError
from bancada_rtc.domain.models import Scenario
from bancada_rtc.domain.value_objects import AttemptState
from bancada_rtc.presentation.views.result_view import ResultView
from bancada_rtc.presentation.views.simulation_view import SimulationView
from bancada_rtc.presentation.workers.simulation_worker import SimulationWorker


class SimulationController(QObject):
    simulation_completed = Signal(object)

    def __init__(
        self,
        view: SimulationView,
        result_view: ResultView,
        service: SimulationService,
        thread_pool: QThreadPool | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._view = view
        self._result_view = result_view
        self._service = service
        self._thread_pool = thread_pool or QThreadPool.globalInstance()
        self._view.simulate_requested.connect(self.start_simulation)
        self._active_worker: SimulationWorker | None = None
        self._scenario_template: Scenario | None = None

    def load_scenario(self, scenario: Scenario) -> None:
        self._scenario_template = scenario
        self._view.regime.setCurrentIndex(self._view.regime.findData(scenario.regime.value))
        self._view.operation_date.setDate(
            QDate(
                scenario.operation_date.year,
                scenario.operation_date.month,
                scenario.operation_date.day,
            )
        )
        self._view.load_input_data(scenario.input_data)

    def start_simulation(self) -> None:
        if self._active_worker is not None:
            return
        self._view.clear_input_errors()
        try:
            input_data = self._view.build_input_data()
            if not input_data:
                raise ValueError("Informe os dados da operação conforme o contrato do motor.")
        except (TypeError, ValueError) as error:
            self._view.show_input_error(str(error), first_field=self._view._last_invalid_field)
            self._result_view.show_message("Dados inválidos", str(error))
            return

        now = datetime.now(UTC)
        if self._scenario_template is not None:
            scenario = replace(
                self._scenario_template,
                regime=self._view.selected_regime(),
                operation_date=self._view.selected_date(),
                input_data=input_data,
                updated_at=now,
            )
        else:
            scenario = Scenario(
                id=uuid4(),
                source_simulation_id=None,
                regime=self._view.selected_regime(),
                operation_date=self._view.selected_date(),
                input_data=input_data,
                created_at=now,
                updated_at=now,
            )
        worker = SimulationWorker(self._service, scenario)
        worker.signals.progress.connect(self._view.status.setText)
        worker.signals.succeeded.connect(self._on_success)
        worker.signals.failed.connect(self._on_failure)
        worker.signals.finished.connect(self._on_finished)
        self._active_worker = worker
        self._view.set_busy(True)
        self._view.status.setText("Simulação em andamento…")
        self._thread_pool.start(worker)

    def _on_success(self, simulation) -> None:
        self._result_view.show_simulation(simulation)
        self.simulation_completed.emit(simulation)

    def _on_failure(self, error: Exception) -> None:
        if isinstance(error, FiscalRejectionError):
            state = "Rejeição fiscal"
        elif isinstance(error, EngineCallError):
            state = {
                AttemptState.TIMEOUT: "Tempo limite excedido",
                AttemptState.UNAVAILABLE: "Motor indisponível",
                AttemptState.CONTRACT_ERROR: "Resposta incompatível",
                AttemptState.PERSISTENCE_ERROR: (
                    "Resultado recebido, mas não foi salvo no histórico"
                ),
            }.get(error.state, "Falha na execução")
        elif isinstance(error, InputValidationError):
            state = "Dados inválidos"
            details = "\n".join(f"{issue.field}: {issue.message}" for issue in error.issues)
            field_keys = {issue.field.rsplit(".", 1)[-1] for issue in error.issues}
            if any(issue.field == "municipio" for issue in error.issues):
                field_keys.add("municipio")
            self._view.show_input_error(details, field_keys=field_keys)
            self._result_view.show_message(state, details)
            return
        else:
            state = "Falha na execução ou ao salvar"
        self._result_view.show_message(state, str(error))

    def _on_finished(self) -> None:
        self._active_worker = None
        self._view.set_busy(False)
        if self._view.simulate_button.isEnabled():
            self._view.status.setText("Pronto para nova tentativa.")
