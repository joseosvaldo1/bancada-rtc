"""Form for collecting the fields required by each local tax engine."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation
from uuid import uuid4

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from bancada_rtc.domain.value_objects import Regime


class SimulationView(QWidget):
    simulate_requested = Signal()

    def __init__(
        self,
        configured: bool = False,
        available_regimes: set[Regime] | None = None,
        readiness_pending: bool = False,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._available_regimes = (
            available_regimes
            if available_regimes is not None
            else set(Regime)
            if configured
            else set()
        )
        self.regime = QComboBox()
        self.regime.addItem("Regime Regular", Regime.REGIME_REGULAR.value)
        self.regime.addItem("Simples Nacional", Regime.SIMPLES_NACIONAL.value)
        self.regime.currentIndexChanged.connect(self.update_availability)

        self.operation_date = QDateEdit(QDate.currentDate())
        self.operation_date.setCalendarPopup(True)
        self.operation_date.dateChanged.connect(self._update_regular_rates_visibility)

        self.regular_fields: dict[str, QLineEdit] = {}
        self.simples_fields: dict[str, QLineEdit] = {}
        self._field_labels: dict[str, str] = {}
        self._invalid_fields: set[QLineEdit] = set()
        self._last_invalid_field: QLineEdit | None = None
        self._dark_theme = False
        self._ready_regimes = set() if readiness_pending else set(self._available_regimes)
        self._engine_messages: dict[Regime, str] = {}
        self._regular_rates = QWidget()
        self._regular_rate_form = QFormLayout(self._regular_rates)
        self._create_regular_form()
        self._create_simples_form()

        self.forms = QStackedWidget()
        self.forms.addWidget(self.regular_form)
        self.forms.addWidget(self.simples_form)
        self.example_button = QPushButton("Preencher exemplo")
        self.example_button.clicked.connect(self.fill_example)
        self.simulate_button = QPushButton("Simular operação")
        self.simulate_button.clicked.connect(self.simulate_requested)
        self.engine_status = QLabel()
        self.engine_status.setWordWrap(True)
        self.status = QLabel()
        self.status.setWordWrap(True)

        form = QFormLayout()
        form.addRow("Regime", self.regime)
        form.addRow("Data da operação", self.operation_date)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.engine_status)
        layout.addWidget(self.forms)
        layout.addWidget(self.example_button)
        layout.addWidget(self.simulate_button)
        layout.addWidget(self.status)
        self.update_availability()
        self._render_engine_status()

    def _create_regular_form(self) -> None:
        self.regular_form = QWidget()
        form = QFormLayout(self.regular_form)
        self._add_text(form, self.regular_fields, "municipio", "Município (código IBGE)", "2304400")
        self._add_text(form, self.regular_fields, "uf", "UF", "CE")
        self._add_text(form, self.regular_fields, "ncm", "NCM", "10063021")
        self._add_text(form, self.regular_fields, "cst", "CST", "200")
        self._add_text(
            form, self.regular_fields, "cClassTrib", "Classificação tributária", "200003"
        )
        self._add_text(form, self.regular_fields, "baseCalculo", "Base de cálculo", "100,00")
        self._add_text(form, self.regular_fields, "quantidade", "Quantidade", "20")
        self._add_text(form, self.regular_fields, "unidade", "Unidade", "KG")
        rate_form = QFormLayout()
        self._add_text(rate_form, self.regular_fields, "cbs", "CBS (%)", "8,8")
        self._add_text(rate_form, self.regular_fields, "ibsEstadual", "IBS estadual (%)", "0,05")
        self._add_text(rate_form, self.regular_fields, "ibsMunicipal", "IBS municipal (%)", "0,05")
        self._regular_rate_form.addRow(rate_form)
        form.addRow(self._regular_rates)

    def _create_simples_form(self) -> None:
        self.simples_form = QWidget()
        form = QFormLayout(self.simples_form)
        self.crt = QComboBox()
        self.crt.addItem("1 — Simples Nacional", "1")
        self.crt.addItem("2 — Simples Nacional, excesso de sublimite", "2")
        self.crt.addItem("4 — Microempreendedor individual", "4")
        form.addRow("CRT", self.crt)
        self.annex = QComboBox()
        for number in range(1, 6):
            self.annex.addItem(f"Anexo {number}", f"anexo{number}")
        form.addRow("Anexo", self.annex)
        self.factor_r = QCheckBox("Aplicar fator R")
        self.factor_r.setChecked(True)
        form.addRow("Fator R", self.factor_r)
        self.sub_limit = QCheckBox("Impedimento de sublimite")
        form.addRow("Sublimite", self.sub_limit)
        self._add_text(form, self.simples_fields, "cAtivSN", "Código da atividade (Simples)", "01")
        self._add_text(
            form, self.simples_fields, "cClassTrib", "Classificação tributária", "000001"
        )
        self._add_text(form, self.simples_fields, "ncm", "NCM", "22030000")
        self._add_text(form, self.simples_fields, "baseCalculo", "Base de cálculo", "1000,00")
        self._add_text(
            form,
            self.simples_fields,
            "valorImpostoSeletivo",
            "Imposto Seletivo (use 0,00 se não houver)",
            "0,00",
        )
        self._add_text(form, self.simples_fields, "pCBSSN", "Alíquota efetiva CBS (%)", "1,1612")
        self._add_text(form, self.simples_fields, "pIBSSN", "Alíquota efetiva IBS (%)", "0,0129")

    def _add_text(
        self,
        form: QFormLayout,
        fields: dict[str, QLineEdit],
        key: str,
        label: str,
        default: str = "",
    ) -> None:
        edit = QLineEdit()
        edit.setPlaceholderText(default)
        edit.setAccessibleName(label)
        edit.textChanged.connect(lambda _text, field=edit: self._clear_field_error(field))
        fields[key] = edit
        self._field_labels[key] = label
        form.addRow(label, edit)

    def selected_regime(self) -> Regime:
        return Regime(self.regime.currentData())

    def selected_date(self) -> date:
        return self.operation_date.date().toPython()

    def build_input_data(self) -> dict:
        if self.selected_regime() is Regime.REGIME_REGULAR:
            fields = self.regular_fields
            payload = {
                "id": f"bancada-rtc-{uuid4()}",
                "versao": "1.0.0",
                "dhFatoGerador": f"{self.selected_date().isoformat()}T10:00:00-03:00",
                "municipio": self._integer(fields["municipio"], "Município"),
                "uf": self._required(fields["uf"], "UF").upper(),
                "tpDoc": 55,
                "itens": [
                    {
                        "numero": 1,
                        "ncm": self._required(fields["ncm"], "NCM"),
                        "cst": self._required(fields["cst"], "CST"),
                        "cClassTrib": self._required(
                            fields["cClassTrib"], "Classificação tributária"
                        ),
                        "baseCalculo": self._decimal(fields["baseCalculo"], "Base de cálculo"),
                        "quantidade": self._decimal(fields["quantidade"], "Quantidade"),
                        "unidade": self._required(fields["unidade"], "Unidade").upper(),
                    }
                ],
            }
            if self.selected_date().year >= 2027:
                payload["itens"][0]["aliquotasNominais"] = {
                    key: self._decimal(fields[key], label)
                    for key, label in (
                        ("cbs", "Alíquota nominal CBS"),
                        ("ibsEstadual", "Alíquota nominal IBS estadual"),
                        ("ibsMunicipal", "Alíquota nominal IBS municipal"),
                    )
                }
            return payload

        fields = self.simples_fields
        return {
            "id": f"bancada-rtc-{uuid4()}",
            "versao": "3.0.0",
            "data": self.selected_date().isoformat(),
            "tpDoc": "55",
            "CRT": self.crt.currentData(),
            "aliquotasEfetivas": {
                "fatorR": self.factor_r.isChecked(),
                "impedimentoSublimite": self.sub_limit.isChecked(),
                self.annex.currentData(): {
                    "pCBSSN": self._decimal_text(fields["pCBSSN"], "Alíquota efetiva CBS"),
                    "pIBSSN": self._decimal_text(fields["pIBSSN"], "Alíquota efetiva IBS"),
                },
            },
            "itens": [
                {
                    "numero": 1,
                    "cAtivSN": self._required(fields["cAtivSN"], "Código da atividade"),
                    "cClassTrib": self._required(fields["cClassTrib"], "Classificação tributária"),
                    "ncm": self._required(fields["ncm"], "NCM"),
                    "baseCalculo": self._decimal_text(fields["baseCalculo"], "Base de cálculo"),
                    "valorImpostoSeletivo": self._decimal_text(
                        fields["valorImpostoSeletivo"], "Imposto Seletivo"
                    ),
                }
            ],
        }

    def fill_example(self) -> None:
        fields = (
            self.regular_fields
            if self.selected_regime() is Regime.REGIME_REGULAR
            else self.simples_fields
        )
        for edit in fields.values():
            edit.setText(edit.placeholderText())
        if self.selected_regime() is Regime.SIMPLES_NACIONAL:
            self.crt.setCurrentIndex(self.crt.findData("1"))
            self.annex.setCurrentIndex(self.annex.findData("anexoI"))
            self.factor_r.setChecked(True)
            self.sub_limit.setChecked(False)

    def load_input_data(self, payload: dict) -> None:
        """Populate visible controls when editing a duplicated scenario."""
        items = payload.get("itens") or [{}]
        item = items[0] if isinstance(items, list) and items and isinstance(items[0], dict) else {}
        if self.selected_regime() is Regime.REGIME_REGULAR:
            values = {
                "municipio": payload.get("municipio"),
                "uf": payload.get("uf"),
                **item,
                **(item.get("aliquotasNominais") or {}),
            }
            for key, edit in self.regular_fields.items():
                if values.get(key) is not None:
                    edit.setText(str(values[key]))
        else:
            values = dict(item)
            for key, edit in self.simples_fields.items():
                if values.get(key) is not None:
                    edit.setText(str(values[key]))
            crt_index = self.crt.findData(str(payload.get("CRT", "1")))
            if crt_index >= 0:
                self.crt.setCurrentIndex(crt_index)
            rates = payload.get("aliquotasEfetivas") or {}
            self.factor_r.setChecked(bool(rates.get("fatorR", False)))
            self.sub_limit.setChecked(bool(rates.get("impedimentoSublimite", False)))
            annex_key = next((key for key in rates if key.startswith("anexo")), "anexoI")
            annex_index = self.annex.findData(annex_key)
            if annex_index >= 0:
                self.annex.setCurrentIndex(annex_index)
            annex_rates = rates.get(annex_key, {})
            for key in ("pCBSSN", "pIBSSN"):
                if annex_rates.get(key) is not None:
                    self.simples_fields[key].setText(str(annex_rates[key]))

    def _required(self, edit: QLineEdit, label: str) -> str:
        value = edit.text().strip()
        if not value:
            self._last_invalid_field = edit
            raise ValueError(f"Preencha o campo {label}.")
        return value

    def _decimal(self, edit: QLineEdit, label: str) -> Decimal:
        value = self._required(edit, label).replace(",", ".")
        try:
            number = Decimal(value)
        except InvalidOperation as error:
            self._last_invalid_field = edit
            raise ValueError(f"Informe um número válido no campo {label}.") from error
        if not number.is_finite():
            self._last_invalid_field = edit
            raise ValueError(f"Informe um número finito no campo {label}.")
        return number

    def _decimal_text(self, edit: QLineEdit, label: str) -> str:
        return format(self._decimal(edit, label), "f")

    def _integer(self, edit: QLineEdit, label: str) -> int:
        value = self._required(edit, label)
        try:
            return int(value)
        except ValueError as error:
            self._last_invalid_field = edit
            raise ValueError(f"Informe um número inteiro no campo {label}.") from error

    def show_input_error(
        self,
        message: str,
        field_keys: set[str] | None = None,
        first_field: QLineEdit | None = None,
    ) -> None:
        self.clear_input_errors()
        self.status.setStyleSheet(
            f"color: {'#ff8f87' if self._dark_theme else '#a3322b'}; font-weight: 600;"
        )
        self.status.setText(message)
        keys = set(field_keys or ())
        if "aliquotasNominais" in keys:
            keys.update({"cbs", "ibsEstadual", "ibsMunicipal"})
        if "aliquotasEfetivas" in keys:
            keys.update({"pCBSSN", "pIBSSN"})
        fields = [self.regular_fields.get(key) or self.simples_fields.get(key) for key in keys]
        fields = [field for field in fields if field is not None]
        if first_field is not None and first_field not in fields:
            fields.insert(0, first_field)
        for field in fields:
            label = field.accessibleName() or "Este campo"
            field.setStyleSheet("QLineEdit { border: 2px solid #b42318; }")
            field.setToolTip(f"Revise este campo: {label}.")
            self._invalid_fields.add(field)
        focus_target = first_field or (fields[0] if fields else None)
        if focus_target is not None:
            focus_target.setFocus()

    def clear_input_errors(self) -> None:
        self.status.setStyleSheet("")
        for field in tuple(self._invalid_fields):
            self._clear_field_error(field)
        self._last_invalid_field = None

    def apply_theme(self, theme: str) -> None:
        self._dark_theme = theme == "dark"
        if self.status.styleSheet():
            self.status.setStyleSheet(
                f"color: {'#ff8f87' if self._dark_theme else '#a3322b'}; font-weight: 600;"
            )

    def _clear_field_error(self, field: QLineEdit) -> None:
        if field in self._invalid_fields:
            field.setStyleSheet("")
            field.setToolTip("")
            self._invalid_fields.discard(field)
            if self._invalid_fields:
                self.status.setText("Campo atualizado. Revise os outros campos destacados.")
            else:
                self.status.setStyleSheet("")
                self.status.setText("Campo atualizado. Tente simular novamente.")

    def set_available_regimes(self, regimes: set[Regime]) -> None:
        self._available_regimes = regimes
        self._ready_regimes.intersection_update(regimes)
        self.update_availability()
        self._render_engine_status()

    def set_engine_readiness(self, regime: Regime, ready: bool, message: str) -> None:
        self._engine_messages[regime] = message
        if ready:
            self._ready_regimes.add(regime)
        else:
            self._ready_regimes.discard(regime)
        self.update_availability()
        self._render_engine_status()

    def _render_engine_status(self) -> None:
        if not self._available_regimes:
            self.engine_status.setText("Nenhum motor local configurado.")
            return
        lines = []
        for regime, label in (
            (Regime.REGIME_REGULAR, "Regime Regular"),
            (Regime.SIMPLES_NACIONAL, "Simples Nacional"),
        ):
            if regime in self._available_regimes:
                state = self._engine_messages.get(regime, "Verificando disponibilidade…")
            else:
                state = "não configurado"
            lines.append(f"{label}: {state}")
        self.engine_status.setText("Estado dos motores  ·  " + "  |  ".join(lines))

    def set_busy(self, busy: bool) -> None:
        self.regime.setEnabled(not busy)
        self.operation_date.setEnabled(not busy)
        self.forms.setEnabled(not busy)
        self.example_button.setEnabled(not busy)
        self.simulate_button.setEnabled(not busy and self.selected_regime() in self._ready_regimes)

    def update_availability(self) -> None:
        regime = self.selected_regime()
        self.forms.setCurrentIndex(0 if regime is Regime.REGIME_REGULAR else 1)
        self._update_regular_rates_visibility()
        available = regime in self._ready_regimes
        self.forms.setEnabled(True)
        self.example_button.setEnabled(True)
        self.simulate_button.setEnabled(available)
        if available:
            self.status.setText(
                "Preencha os campos da operação. A aplicação enviará os dados ao motor local."
            )
        elif regime in self._available_regimes:
            self.status.setText("Motor inicializando ou indisponível. Aguarde a confirmação.")
        else:
            self.status.setText(
                "Motor deste regime não configurado. Configure RTC_REGULAR_* ou "
                "RTC_SIMPLES_* com os caminhos e a URL local."
            )

    def _update_regular_rates_visibility(self) -> None:
        show_rates = (
            self.selected_regime() is Regime.REGIME_REGULAR and self.selected_date().year >= 2027
        )
        self._regular_rates.setVisible(show_rates)
