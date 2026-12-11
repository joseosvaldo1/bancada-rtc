"""Simulation task with signals marshalled back to the GUI thread."""

from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, Signal

from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.domain.models import Scenario, Simulation


class WorkerSignals(QObject):
    progress = Signal(str)
    succeeded = Signal(object)
    failed = Signal(Exception)
    finished = Signal()


class SimulationWorker(QRunnable):
    def __init__(self, service: SimulationService, scenario: Scenario) -> None:
        super().__init__()
        self._service = service
        self._scenario = scenario
        self.signals = WorkerSignals()

    def run(self) -> None:
        try:
            self.signals.progress.emit("Consultando motor e validando versão…")
            simulation: Simulation = self._service.execute(self._scenario)
        except Exception as error:
            self.signals.failed.emit(error)
        else:
            self.signals.succeeded.emit(simulation)
        finally:
            self.signals.finished.emit()
