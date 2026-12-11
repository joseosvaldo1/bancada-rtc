"""Friendly simulation report with a readable summary and technical response."""

from __future__ import annotations

import json
import re
from decimal import Decimal, InvalidOperation
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGridLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from bancada_rtc.domain.models import Simulation
from bancada_rtc.domain.value_objects import CompletionState

_METRIC_LABELS = {
    "vBC": "Base de cálculo",
    "vIBS": "IBS total",
    "vCBS": "CBS",
    "vIBSUF": "IBS estadual",
    "vIBSMun": "IBS municipal",
    "vIBSSN": "IBS do Simples Nacional",
    "vCBSSN": "CBS do Simples Nacional",
    "vIS": "Imposto Seletivo",
    "vTotal": "Total",
}
_MONEY_KEYS = set(_METRIC_LABELS)


class ResultView(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._dark_theme = False
        self._state_tone = "neutral"
        self.state = QLabel("Nenhuma simulação executada.")
        self.state.setObjectName("resultState")
        self.subtitle = QLabel("O resultado aparecerá aqui após a simulação.")
        self.subtitle.setObjectName("resultSubtitle")
        self.subtitle.setWordWrap(True)
        self.summary_cards = QGridLayout()
        self.metrics = QGridLayout()
        self.notice = QLabel()
        self.notice.setWordWrap(True)
        self.notice.hide()
        self.error_details = QLabel()
        self.error_details.setWordWrap(True)
        self.error_details.hide()

        summary = QWidget()
        summary_layout = QVBoxLayout(summary)
        summary_layout.setContentsMargins(14, 14, 14, 14)
        summary_layout.setSpacing(14)
        summary_layout.addLayout(self.summary_cards)
        summary_layout.addWidget(self.notice)
        summary_layout.addWidget(self.error_details)
        metrics_title = QLabel("Valores retornados pelo motor")
        metrics_title.setStyleSheet("font-size: 18px; font-weight: 700;")
        summary_layout.addWidget(metrics_title)
        summary_layout.addLayout(self.metrics)
        summary_layout.addStretch(1)

        summary_scroll = QScrollArea()
        summary_scroll.setWidgetResizable(True)
        summary_scroll.setFrameShape(QFrame.Shape.NoFrame)
        summary_scroll.setWidget(summary)

        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        copy_button = QPushButton("Copiar resposta")
        copy_button.clicked.connect(self._copy_response)
        technical_page = QWidget()
        technical_layout = QVBoxLayout(technical_page)
        technical_layout.addWidget(QLabel("Resposta original da API, para conferência técnica."))
        technical_layout.addWidget(self.details)
        technical_layout.addWidget(copy_button, alignment=Qt.AlignmentFlag.AlignRight)

        self.memory_details = QPlainTextEdit()
        self.memory_details.setReadOnly(True)
        memory_page = QWidget()
        memory_layout = QVBoxLayout(memory_page)
        memory_layout.addWidget(QLabel("Memória detalhada disponibilizada pelo motor oficial."))
        memory_layout.addWidget(self.memory_details)

        self.pages = QTabWidget()
        self.pages.addTab(summary_scroll, "Resumo")
        self.pages.addTab(memory_page, "Memória de cálculo")
        self.pages.addTab(technical_page, "Resposta da API")

        header = QFrame()
        header.setObjectName("resultHeader")
        header_layout = QVBoxLayout(header)
        header_layout.addWidget(self.state)
        header_layout.addWidget(self.subtitle)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)
        layout.addWidget(header)
        layout.addWidget(self.pages, 1)
        self.apply_theme("light")

    def apply_theme(self, theme: str) -> None:
        self._dark_theme = theme == "dark"
        if self._dark_theme:
            self.setStyleSheet(
                "QLabel { color: #f1f3f4; }"
                "QPlainTextEdit { background: #202124; color: #f1f3f4; "
                "border: 1px solid #5f6368; selection-background-color: #365f91; }"
                "QTabBar::tab { background: #303134; color: #e8eaed; padding: 7px 12px; }"
                "QTabBar::tab:selected { background: #45474b; color: #ffffff; }"
                "QTabWidget::pane { border: 1px solid #5f6368; }"
                "QFrame#resultHeader { background: #292a2d; border: 1px solid #5f6368; "
                "border-radius: 12px; padding: 12px; }"
                "QFrame#resultInfoCard, QFrame#resultMetricCard { background: #292a2d; "
                "border: 1px solid #5f6368; border-radius: 8px; padding: 8px; }"
                "QLabel#resultCardTitle { color: #d3dbe5; font-size: 14px; border: none; }"
                "QLabel#resultCardValue { color: #ffffff; font-size: 17px; font-weight: 700; "
                "border: none; }"
                "QLabel#resultMetricValue { color: #ffffff; font-size: 23px; font-weight: 700; "
                "border: none; }"
                "QLabel#resultSubtitle { color: #e8eaed; font-size: 15px; }"
                "QLabel#resultEmpty { color: #e8eaed; font-size: 15px; }"
            )
            self.notice.setStyleSheet(
                "background: #3b301b; color: #ffe2a3; border: 1px solid #806327; "
                "font-size: 15px; border-radius: 8px; padding: 12px;"
            )
        else:
            self.setStyleSheet(
                "QFrame#resultHeader { background: #f2f7fb; border: 1px solid #d8e3ed; "
                "border-radius: 12px; padding: 12px; }"
                "QFrame#resultInfoCard, QFrame#resultMetricCard { background: #ffffff; "
                "border: 1px solid #d8e3ed; border-radius: 8px; padding: 8px; }"
                "QLabel#resultCardTitle { color: #42566b; font-size: 14px; border: none; }"
                "QLabel#resultCardValue { color: #1e2d3d; font-size: 17px; font-weight: 700; "
                "border: none; }"
                "QLabel#resultMetricValue { color: #10263f; font-size: 23px; font-weight: 700; "
                "border: none; }"
                "QLabel#resultSubtitle { color: #405368; font-size: 15px; }"
                "QLabel#resultEmpty { color: #405368; font-size: 15px; }"
            )
            self.notice.setStyleSheet(
                "background: #fff4dc; color: #704d09; border: 1px solid #f0d28f; "
                "font-size: 15px; border-radius: 8px; padding: 12px;"
            )
        self._apply_state_tone()

    def _apply_state_tone(self) -> None:
        colors = {
            "success": "#72d6a2" if self._dark_theme else "#16734a",
            "warning": "#ffd166" if self._dark_theme else "#8a5a00",
            "error": "#ff8f87" if self._dark_theme else "#a3322b",
            "neutral": "#e8eaed" if self._dark_theme else "#526477",
        }
        self.state.setStyleSheet(
            f"font-size: 23px; font-weight: 700; padding: 2px 0; color: {colors[self._state_tone]};"
        )

    def show_message(self, state: str, details: str) -> None:
        self.state.setText(state)
        self._state_tone = "error"
        self._apply_state_tone()
        self.subtitle.setText(
            "A simulação não foi concluída. Revise os dados ou a conexão com o motor."
        )
        self.notice.hide()
        self.error_details.setText(details)
        self.error_details.show()
        self.details.setPlainText(details)
        self.memory_details.clear()
        self.pages.setCurrentIndex(0)

    def show_simulation(self, simulation: Simulation) -> None:
        warned = simulation.completion_state is CompletionState.COMPLETED_WITH_WARNINGS
        self.state.setText("Simulação concluída com avisos" if warned else "Simulação concluída")
        self._state_tone = "warning" if warned else "success"
        self._apply_state_tone()
        self.subtitle.setText(
            "O motor concluiu o cálculo. Confira os valores e eventuais avisos "
            "antes de usar o resultado."
            if warned
            else "O motor concluiu o cálculo e retornou os valores abaixo."
        )
        self.error_details.hide()
        self._clear_layout(self.summary_cards)
        self._clear_layout(self.metrics)

        metadata = (
            ("Regime", _regime_label(simulation.regime.value)),
            ("Data da operação", simulation.operation_date.strftime("%d/%m/%Y")),
            ("Versão do motor", simulation.engine_release),
            ("Banco do motor", simulation.engine_database_version or "Indisponível"),
        )
        for index, (label, value) in enumerate(metadata):
            self.summary_cards.addWidget(_info_card(label, value), 0, index)
        self.summary_cards.addWidget(_info_card("Identificador", str(simulation.id)), 1, 0, 1, 2)
        self.summary_cards.addWidget(
            _info_card("Executada em", simulation.executed_at.strftime("%d/%m/%Y %H:%M UTC")),
            1,
            2,
            1,
            2,
        )

        try:
            response = json.loads(simulation.response_payload, parse_float=Decimal)
        except (json.JSONDecodeError, InvalidOperation):
            response = None
        metrics = _extract_metrics(response)
        if metrics:
            for index, (key, value) in enumerate(metrics[:8]):
                row, column = divmod(index, 4)
                self.metrics.addWidget(
                    _metric_card(_metric_label(key), _format_metric(key, value)), row, column
                )
        else:
            empty = QLabel(
                "O motor não retornou totais monetários reconhecidos para exibição resumida."
            )
            empty.setObjectName("resultEmpty")
            empty.setWordWrap(True)
            self.metrics.addWidget(empty, 0, 0)

        notices = _extract_notices(response)
        if warned and not notices:
            notices = ["O motor sinalizou cálculo simulado ou avisos na operação."]
        if notices:
            self.notice.setText("Avisos do motor:\n• " + "\n• ".join(notices))
            self.notice.show()
        else:
            self.notice.hide()

        self.details.setPlainText(_pretty_json(simulation.response_payload))
        memory = _find_value(response, "memoriaCalculo")
        if memory is None:
            self.memory_details.setPlainText(
                "O motor não retornou uma memória de cálculo separada nesta resposta."
            )
        else:
            self.memory_details.setPlainText(_pretty_value(memory))
        self.pages.setCurrentIndex(0)

    def _copy_response(self) -> None:
        app = QApplication.instance()
        if app is not None:
            app.clipboard().setText(self.details.toPlainText())

    @staticmethod
    def _clear_layout(layout: QGridLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()


def _info_card(title: str, value: str) -> QFrame:
    card = QFrame()
    card.setObjectName("resultInfoCard")
    layout = QVBoxLayout(card)
    label = QLabel(title)
    label.setObjectName("resultCardTitle")
    text = QLabel(value)
    text.setWordWrap(True)
    text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
    text.setObjectName("resultCardValue")
    layout.addWidget(label)
    layout.addWidget(text)
    return card


def _metric_card(title: str, value: str) -> QFrame:
    card = _info_card(title, value)
    card.setObjectName("resultMetricCard")
    labels = card.findChildren(QLabel)
    if len(labels) > 1:
        labels[1].setObjectName("resultMetricValue")
    return card


def _regime_label(value: str) -> str:
    return {
        "REGIME_REGULAR": "Regime Regular",
        "SIMPLES_NACIONAL": "Simples Nacional",
    }.get(value, value)


def _extract_metrics(payload: Any) -> list[tuple[str, Any]]:
    if not isinstance(payload, dict):
        return []
    for key in ("total", "totais", "totalOperacao"):
        value = payload.get(key)
        if isinstance(value, (dict, list)):
            metrics = _numeric_tax_values(value)
            if metrics:
                return metrics
    items = payload.get("objetos")
    if isinstance(items, list):
        for item in items:
            if isinstance(item, dict) and isinstance(item.get("tribCalc"), (dict, list)):
                metrics = _numeric_tax_values(item["tribCalc"])
                if metrics:
                    return metrics
    return _numeric_tax_values(payload)


def _numeric_tax_values(value: Any) -> list[tuple[str, Any]]:
    found: list[tuple[str, Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if isinstance(key, str) and re.fullmatch(r"v[A-Z][A-Za-z0-9]*", key):
                if isinstance(child, (str, int, Decimal)) and _is_numeric(child):
                    found.append((key, child))
            elif isinstance(child, (dict, list)):
                found.extend(_numeric_tax_values(child))
    elif isinstance(value, list):
        for child in value:
            found.extend(_numeric_tax_values(child))
    return found


def _is_numeric(value: Any) -> bool:
    try:
        number = Decimal(str(value))
    except InvalidOperation:
        return False
    return number.is_finite()


def _metric_label(key: str) -> str:
    if key in _METRIC_LABELS:
        return _METRIC_LABELS[key]
    words = re.sub(r"(?<!^)(?=[A-Z])", " ", key[1:]).strip()
    return words or key


def _format_metric(key: str, value: Any) -> str:
    if key not in _MONEY_KEYS:
        return str(value)
    number = Decimal(str(value))
    formatted = f"{number:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _extract_notices(value: Any) -> list[str]:
    notices: list[str] = []
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in {"avisos", "warnings", "x-warning-dados-simulados"} and child:
                if isinstance(child, list):
                    notices.extend(str(item) for item in child)
                else:
                    notices.append(str(child))
            elif isinstance(child, (dict, list)):
                notices.extend(_extract_notices(child))
    elif isinstance(value, list):
        for child in value:
            notices.extend(_extract_notices(child))
    return list(dict.fromkeys(notices))


def _pretty_json(document: str) -> str:
    try:
        payload = json.loads(document, parse_float=Decimal)
    except (json.JSONDecodeError, InvalidOperation):
        return document
    return _render_pretty(payload)


def _pretty_value(value: Any) -> str:
    return _render_pretty(value)


def _render_pretty(value: Any) -> str:
    replacements: dict[str, str] = {}

    def remember_decimal(child: Any) -> Any:
        if isinstance(child, Decimal):
            marker = f"__RTC_DECIMAL_{len(replacements)}__"
            replacements[marker] = format(child, "f")
            return marker
        if isinstance(child, dict):
            return {key: remember_decimal(item) for key, item in child.items()}
        if isinstance(child, list):
            return [remember_decimal(item) for item in child]
        return child

    formatted = json.dumps(remember_decimal(value), ensure_ascii=False, indent=2)
    for marker, decimal in replacements.items():
        formatted = formatted.replace(json.dumps(marker), decimal)
    return formatted


def _find_value(value: Any, target: str) -> Any | None:
    if isinstance(value, dict):
        if target in value:
            return value[target]
        for child in value.values():
            found = _find_value(child, target)
            if found is not None:
                return found
    elif isinstance(value, list):
        for child in value:
            found = _find_value(child, target)
            if found is not None:
                return found
    return None
