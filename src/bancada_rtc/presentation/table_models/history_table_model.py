"""Read-only table model for completed simulations."""

from __future__ import annotations

from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt

from bancada_rtc.domain.models import Simulation


class HistoryTableModel(QAbstractTableModel):
    HEADERS = ("Regime", "Data da operação", "Executada em (UTC)", "Versão do motor")

    def __init__(self, simulations: list[Simulation] | None = None) -> None:
        super().__init__()
        self._simulations = simulations or []

    def rowCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self._simulations)

    def columnCount(self, parent: QModelIndex | None = None) -> int:
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def data(self, index: QModelIndex, role: int = Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role != Qt.ItemDataRole.DisplayRole:
            return None
        simulation = self._simulations[index.row()]
        values = (
            simulation.regime.value,
            simulation.operation_date.isoformat(),
            simulation.executed_at.isoformat().replace("+00:00", "Z"),
            simulation.engine_release,
        )
        return values[index.column()]

    def headerData(
        self,
        section: int,
        orientation: Qt.Orientation,
        role: int = Qt.ItemDataRole.DisplayRole,
    ):
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return None

    def simulation_at(self, row: int) -> Simulation:
        return self._simulations[row]

    def replace(self, simulations: list[Simulation]) -> None:
        self.beginResetModel()
        self._simulations = list(simulations)
        self.endResetModel()
