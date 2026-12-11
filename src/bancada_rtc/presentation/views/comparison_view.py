"""Side-by-side comparison of mapped values and unavailable fields."""

from __future__ import annotations

import json

from PySide6.QtWidgets import QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from bancada_rtc.domain.models import Comparison


class ComparisonView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.output = QTableWidget(0, 3)
        self.output.setHorizontalHeaderLabels(("Campo", "Cenário A", "Cenário B"))
        self.output.horizontalHeader().setStretchLastSection(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.output)

    def show_comparison(self, comparison: Comparison) -> None:
        rows: list[tuple[str, str, str]] = []
        for name, (left, right) in sorted(comparison.input_differences.items()):
            rows.append((f"Entrada · {name}", self._display(left), self._display(right)))
        for name, (left, right) in sorted(comparison.result_differences.items()):
            rows.append((f"Resultado · {name}", self._display(left), self._display(right)))
        rows.extend(
            (field, "Indisponível", "Indisponível") for field in comparison.unavailable_fields
        )
        self.output.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column_index, value in enumerate(row):
                self.output.setItem(row_index, column_index, QTableWidgetItem(value))

    @staticmethod
    def _display(value: object) -> str:
        if isinstance(value, (dict, list)):
            return json.dumps(value, ensure_ascii=False, default=str)
        return str(value)
