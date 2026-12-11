"""Checks configured engine versions without blocking the interface."""

from __future__ import annotations

from PySide6.QtCore import QObject, QRunnable, Signal

from bancada_rtc.application.ports import EngineClient
from bancada_rtc.domain.value_objects import Regime


class ReadinessSignals(QObject):
    checked = Signal(object, object)


class EngineReadinessWorker(QRunnable):
    def __init__(self, regime: Regime, client: EngineClient) -> None:
        super().__init__()
        self._regime = regime
        self._client = client
        self.signals = ReadinessSignals()

    def run(self) -> None:
        try:
            result = self._client.verify_metadata()
        except Exception as error:
            self.signals.checked.emit(self._regime, error)
        else:
            self.signals.checked.emit(self._regime, result)
