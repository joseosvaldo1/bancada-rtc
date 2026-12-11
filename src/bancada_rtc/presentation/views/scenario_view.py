"""Editable view for a scenario duplicated from history."""

from __future__ import annotations

from datetime import date, datetime

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import QDateEdit, QLabel, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget

from bancada_rtc.domain.models import Scenario
from bancada_rtc.domain.value_objects import parse_json_object
from bancada_rtc.infrastructure.api_clients.contract_serialization import (
    serialize_json_preserving_decimals,
)


class ScenarioView(QWidget):
    save_requested = Signal()
    simulate_requested = Signal()

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.operation_date = QDateEdit(QDate.currentDate())
        self.operation_date.setCalendarPopup(True)
        self.input_json = QPlainTextEdit()
        self.status = QLabel("Cenário duplicado editável; o original permanece preservado.")
        self.save_button = QPushButton("Salvar cenário")
        self.simulate_button = QPushButton("Simular cenário editado")
        self.save_button.clicked.connect(self.save_requested)
        self.simulate_button.clicked.connect(self.simulate_requested)
        layout = QVBoxLayout(self)
        layout.addWidget(self.status)
        layout.addWidget(self.operation_date)
        layout.addWidget(self.input_json)
        layout.addWidget(self.save_button)
        layout.addWidget(self.simulate_button)
        self._scenario: Scenario | None = None

    def load_scenario(self, scenario: Scenario) -> None:
        self._scenario = scenario
        self.operation_date.setDate(
            QDate(
                scenario.operation_date.year,
                scenario.operation_date.month,
                scenario.operation_date.day,
            )
        )
        self.input_json.setPlainText(serialize_json_preserving_decimals(scenario.input_data))

    def edited_values(self) -> tuple[Scenario, date, dict]:
        if self._scenario is None:
            raise RuntimeError("Nenhum cenário duplicado foi carregado.")
        data = parse_json_object(self.input_json.toPlainText())
        operation_date = self.operation_date.date().toPython()
        if isinstance(data.get("data"), str):
            data["data"] = operation_date.isoformat()
        if isinstance(data.get("dhFatoGerador"), str):
            instant = datetime.fromisoformat(data["dhFatoGerador"])
            data["dhFatoGerador"] = instant.replace(
                year=operation_date.year,
                month=operation_date.month,
                day=operation_date.day,
            ).isoformat()
        return self._scenario, operation_date, data
