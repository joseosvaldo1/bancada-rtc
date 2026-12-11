from bancada_rtc.presentation.views.history_view import HistoryView


def test_history_view_shows_empty_state_and_saved_details(qtbot, scenario, simulation) -> None:
    view = HistoryView()
    qtbot.addWidget(view)
    view.show()

    view.show_simulations([])
    assert not view.empty_notice.isHidden()
    assert view.model.rowCount() == 0

    view.show_simulations([simulation])
    view.show_details(simulation, scenario.input_data)
    assert view.empty_notice.isHidden()
    assert view.model.rowCount() == 1
    assert "100.0001" in view.details.toPlainText()
    assert "V0074" in view.details.toPlainText()
