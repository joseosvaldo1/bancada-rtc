"""Coordinates duplication and editing of persisted operation scenarios."""

from __future__ import annotations

from uuid import UUID

from PySide6.QtCore import QObject, Signal

from bancada_rtc.application.scenario_service import ScenarioService
from bancada_rtc.domain.models import Scenario
from bancada_rtc.presentation.views.scenario_view import ScenarioView


class ScenarioController(QObject):
    scenario_ready = Signal(object)
    simulation_requested = Signal(object)

    def __init__(self, view: ScenarioView, service: ScenarioService, parent: QObject | None = None):
        super().__init__(parent)
        self._view = view
        self._service = service
        self._view.save_requested.connect(self.save_edits)
        self._view.simulate_requested.connect(self.simulate_edits)
        self._scenario: Scenario | None = None

    def duplicate(self, simulation_id: UUID) -> None:
        self._scenario = self._service.duplicate(simulation_id)
        self._view.load_scenario(self._scenario)
        self.scenario_ready.emit(self._scenario)

    def save_edits(self) -> None:
        if self._scenario is None:
            return
        try:
            scenario, operation_date, input_data = self._view.edited_values()
            self._scenario = self._service.edit(scenario, operation_date, input_data)
        except (TypeError, ValueError) as error:
            self._view.status.setText(f"Dados inválidos: {error}")
            return
        self._view.status.setText("Cenário duplicado salvo; o registro original permanece intacto.")

    def simulate_edits(self) -> None:
        if self._scenario is None:
            return
        try:
            scenario, operation_date, input_data = self._view.edited_values()
            self._scenario = self._service.edit(scenario, operation_date, input_data)
        except (TypeError, ValueError) as error:
            self._view.status.setText(f"Dados inválidos: {error}")
            return
        self._view.status.setText("Executando uma nova simulação do cenário editado.")
        self.simulation_requested.emit(self._scenario)
