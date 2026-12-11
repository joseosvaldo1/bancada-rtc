"""Loads persistent history and shows the selected immutable snapshot."""

from __future__ import annotations

from PySide6.QtCore import QObject

from bancada_rtc.application.history_service import HistoryService
from bancada_rtc.presentation.views.history_view import HistoryView


class HistoryController(QObject):
    def __init__(self, view: HistoryView, service: HistoryService, parent: QObject | None = None):
        super().__init__(parent)
        self._view = view
        self._service = service
        self._simulations = []
        self._view.simulation_selected.connect(self.show_selected)
        self.refresh()

    def refresh(self) -> None:
        self._simulations = self._service.list_simulations()
        self._view.show_simulations(self._simulations)

    def show_selected(self, row: int) -> None:
        if row < 0 or row >= len(self._simulations):
            return
        simulation = self._simulations[row]
        scenario = self._service.get_scenario(simulation.scenario_id)
        self._view.show_details(simulation, scenario.input_data if scenario else {})
