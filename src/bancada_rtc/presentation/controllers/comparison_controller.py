"""Coordinates semantic comparison of two saved simulation snapshots."""

from __future__ import annotations

from uuid import UUID

from PySide6.QtCore import QObject

from bancada_rtc.application.comparison_service import ComparisonService
from bancada_rtc.presentation.views.comparison_view import ComparisonView


class ComparisonController(QObject):
    def __init__(
        self,
        view: ComparisonView,
        service: ComparisonService,
        input_field_mapping: dict[str, tuple[str, str]] | None = None,
        result_field_mapping: dict[str, tuple[str, str]] | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._view = view
        self._service = service
        self._input_mapping = input_field_mapping or {}
        self._result_mapping = result_field_mapping or {}

    def compare(self, simulation_ids: tuple[UUID, UUID]) -> None:
        comparison = self._service.compare(
            simulation_ids[0],
            simulation_ids[1],
            self._input_mapping,
            self._result_mapping,
        )
        self._view.show_comparison(comparison)
