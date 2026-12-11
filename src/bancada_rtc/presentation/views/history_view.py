"""History list and immutable simulation details."""

from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from bancada_rtc.domain.models import Simulation
from bancada_rtc.presentation.table_models.history_table_model import HistoryTableModel


class HistoryView(QWidget):
    simulation_selected = Signal(int)
    duplicate_requested = Signal(object)
    compare_requested = Signal(object)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.empty_notice = QLabel("Ainda não há simulações concluídas no histórico.")
        self.table = QTableView()
        self.model = HistoryTableModel()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.ExtendedSelection)
        self.table.selectionModel().currentRowChanged.connect(
            lambda current, _previous: (
                self.simulation_selected.emit(current.row()) if current.isValid() else None
            )
        )
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.duplicate_button = QPushButton("Duplicar cenário selecionado")
        self.compare_button = QPushButton("Comparar cenários selecionados")
        self.duplicate_button.clicked.connect(self._request_duplicate)
        self.compare_button.clicked.connect(self._request_comparison)
        actions = QHBoxLayout()
        actions.addWidget(self.duplicate_button)
        actions.addWidget(self.compare_button)
        layout = QVBoxLayout(self)
        layout.addWidget(self.empty_notice)
        layout.addWidget(self.table)
        layout.addLayout(actions)
        layout.addWidget(self.details)

    def show_simulations(self, simulations: list[Simulation]) -> None:
        self.model.replace(simulations)
        self.empty_notice.setVisible(not simulations)
        self.table.setVisible(bool(simulations))

    def show_details(self, simulation: Simulation, input_data: dict) -> None:
        import json

        payload = json.dumps(input_data, ensure_ascii=False, indent=2, default=str)
        self.details.setPlainText(
            f"Estado: {simulation.completion_state.value}\n"
            f"Versão do contrato: {simulation.contract_version}\n"
            f"Versão do motor: {simulation.engine_release}\n"
            "Versão da aplicação do motor: "
            f"{simulation.engine_application_version or 'indisponível'}\n"
            f"Versão do banco do motor: {simulation.engine_database_version or 'indisponível'}\n"
            f"Ambiente do motor: {simulation.engine_environment or 'indisponível'}\n"
            f"Entradas do cenário:\n{payload}\n\n"
            f"Payload enviado:\n{simulation.request_payload}\n\n"
            f"Resposta do motor:\n{simulation.response_payload}"
        )

    def _request_duplicate(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if rows:
            self.duplicate_requested.emit(self.model.simulation_at(rows[0].row()).id)

    def _request_comparison(self) -> None:
        rows = self.table.selectionModel().selectedRows()
        if len(rows) == 2:
            self.compare_requested.emit(
                tuple(self.model.simulation_at(row.row()).id for row in rows)
            )
