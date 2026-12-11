from bancada_rtc.domain.value_objects import Regime
from bancada_rtc.presentation.views.simulation_view import SimulationView


def test_simulation_view_enables_only_configured_regime(qtbot) -> None:
    view = SimulationView(available_regimes={Regime.REGIME_REGULAR})
    qtbot.addWidget(view)
    view.show()

    assert view.simulate_button.isEnabled()
    view.regime.setCurrentIndex(view.regime.findData(Regime.SIMPLES_NACIONAL.value))
    assert not view.simulate_button.isEnabled()
    assert "não configurado" in view.status.text()


def test_input_error_remains_readable_in_dark_mode(qtbot) -> None:
    view = SimulationView(configured=True)
    qtbot.addWidget(view)
    field = view.regular_fields["ncm"]

    view.show_input_error("Informe um NCM válido.", first_field=field)
    view.apply_theme("dark")

    assert view.status.text() == "Informe um NCM válido."
    assert "#ff8f87" in view.status.styleSheet()
    assert "#b42318" in field.styleSheet()


def test_simulation_waits_until_configured_engine_is_verified(qtbot) -> None:
    view = SimulationView(available_regimes={Regime.REGIME_REGULAR}, readiness_pending=True)
    qtbot.addWidget(view)

    assert not view.simulate_button.isEnabled()
    assert "Verificando disponibilidade" in view.engine_status.text()

    view.set_engine_readiness(Regime.REGIME_REGULAR, True, "pronto para uso (versão 1.7.3)")

    assert view.simulate_button.isEnabled()
    assert "pronto para uso (versão 1.7.3)" in view.engine_status.text()
