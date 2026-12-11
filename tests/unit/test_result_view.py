from dataclasses import replace

from PySide6.QtWidgets import QLabel

from bancada_rtc.domain.value_objects import CompletionState
from bancada_rtc.presentation.views.result_view import ResultView


def test_result_view_separates_warning_completion_and_keeps_engine_response(
    qtbot, simulation
) -> None:
    view = ResultView()
    qtbot.addWidget(view)
    warned = replace(
        simulation,
        completion_state=CompletionState.COMPLETED_WITH_WARNINGS,
        response_payload='{"total":{"vCBS":"12.34"},"avisos":["Alíquota simulada"]}',
    )

    view.show_simulation(warned)

    assert view.state.text() == "Simulação concluída com avisos"
    assert "12.34" in view.details.toPlainText()
    assert any("R$ 12,34" in label.text() for label in view.findChildren(QLabel))
    assert "Alíquota simulada" in view.details.toPlainText()
    assert any(label.text() == "V0074" for label in view.findChildren(QLabel))
    assert view.pages.tabText(1) == "Memória de cálculo"
    assert view.pages.tabText(2) == "Resposta da API"


def test_result_view_uses_readable_text_colors_in_dark_mode(qtbot, simulation) -> None:
    view = ResultView()
    qtbot.addWidget(view)

    view.apply_theme("dark")
    view.show_simulation(simulation)

    stylesheet = view.styleSheet()
    assert "QLabel { color: #f1f3f4; }" in stylesheet
    assert "QPlainTextEdit { background: #202124; color: #f1f3f4;" in stylesheet
    assert "QTabBar::tab:selected { background: #45474b; color: #ffffff; }" in stylesheet
