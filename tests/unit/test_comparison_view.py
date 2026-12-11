from uuid import uuid4

from bancada_rtc.domain.models import Comparison
from bancada_rtc.presentation.views.comparison_view import ComparisonView


def test_comparison_view_renders_differences_and_unavailable_values(qtbot) -> None:
    view = ComparisonView()
    qtbot.addWidget(view)
    comparison = Comparison(
        left_simulation_id=uuid4(),
        right_simulation_id=uuid4(),
        input_differences={"base": ("100.00", "120.00")},
        result_differences={"cbs": ("12.00", "14.40")},
        unavailable_fields=("resultado.esquerda.total.vIBS",),
    )

    view.show_comparison(comparison)

    assert view.output.rowCount() == 3
    assert view.output.item(0, 0).text() == "Entrada · base"
    assert view.output.item(0, 1).text() == "100.00"
    assert view.output.item(1, 0).text() == "Resultado · cbs"
    assert view.output.item(2, 1).text() == "Indisponível"
