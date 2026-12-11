"""Main window wiring simulation and history views using MVC controllers."""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from PySide6.QtCore import QSettings, Qt, QThreadPool, QTimer
from PySide6.QtGui import QAction, QActionGroup, QCloseEvent, QIcon
from PySide6.QtWidgets import QApplication, QMainWindow, QMenu, QTabWidget, QToolButton

from bancada_rtc.application.comparison_service import ComparisonService
from bancada_rtc.application.history_service import HistoryService
from bancada_rtc.application.ports import EngineClient
from bancada_rtc.application.scenario_service import ScenarioService
from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.errors import EngineCallError
from bancada_rtc.domain.value_objects import AttemptState, EngineMetadata, Regime
from bancada_rtc.infrastructure.engines.process_manager import EngineProcessManager
from bancada_rtc.infrastructure.persistence.history_repository import SQLiteHistoryRepository
from bancada_rtc.presentation.controllers.comparison_controller import ComparisonController
from bancada_rtc.presentation.controllers.history_controller import HistoryController
from bancada_rtc.presentation.controllers.scenario_controller import ScenarioController
from bancada_rtc.presentation.controllers.simulation_controller import SimulationController
from bancada_rtc.presentation.views.comparison_view import ComparisonView
from bancada_rtc.presentation.views.history_view import HistoryView
from bancada_rtc.presentation.views.result_view import ResultView
from bancada_rtc.presentation.views.scenario_view import ScenarioView
from bancada_rtc.presentation.views.simulation_view import SimulationView
from bancada_rtc.presentation.workers.engine_readiness_worker import EngineReadinessWorker


class MainWindow(QMainWindow):
    def __init__(
        self,
        repository: SQLiteHistoryRepository,
        settings: AppSettings,
        simulation_service: SimulationService | None = None,
        clients: Mapping[Regime, EngineClient] | None = None,
    ) -> None:
        super().__init__()
        self._settings = settings
        self._theme_settings = QSettings("BancadaRTC", "BancadaRTC")
        self._clients = dict(clients or {})
        self._readiness_pool = QThreadPool.globalInstance()
        self._pending_engine_checks: set[Regime] = set()
        self._readiness_workers: dict[Regime, EngineReadinessWorker] = {}
        self._process_manager = EngineProcessManager(self)
        self._process_manager.process_error.connect(self._on_process_error)
        self.setWindowTitle("Bancada RTC — Simulações")
        app_icon = QIcon(str(Path(__file__).resolve().parents[1] / "assets" / "bancada-rtc.svg"))
        self.setWindowIcon(app_icon)
        if QApplication.instance() is not None:
            QApplication.instance().setWindowIcon(app_icon)
        self.resize(1000, 720)
        tabs = QTabWidget()
        self.simulation_view = SimulationView(
            configured=bool(self._clients),
            available_regimes=set(self._clients),
            readiness_pending=True,
        )
        self._process_manager.start_configured("Regime Regular", settings.regular)
        self._process_manager.start_configured("Simples Nacional", settings.simples)
        self.result_view = ResultView()
        self.history_view = HistoryView()
        self.scenario_view = ScenarioView()
        self.comparison_view = ComparisonView()
        simulation_page = QTabWidget()
        simulation_page.addTab(self.simulation_view, "Operação")
        simulation_page.addTab(self.result_view, "Resultado")
        self.simulation_page = simulation_page
        tabs.addTab(simulation_page, "Simular")
        tabs.addTab(self.history_view, "Histórico")
        tabs.addTab(self.scenario_view, "Cenário duplicado")
        tabs.addTab(self.comparison_view, "Comparação")
        self.setCentralWidget(tabs)
        self.tabs = tabs
        self._create_theme_menu()
        self._history_controller = HistoryController(
            self.history_view, HistoryService(repository), self
        )
        self._scenario_controller = ScenarioController(
            self.scenario_view, ScenarioService(repository), self
        )
        self._comparison_controller = ComparisonController(
            self.comparison_view,
            ComparisonService(repository),
            input_field_mapping={
                "ncm": ("itens.0.ncm", "itens.0.ncm"),
                "classificação": ("itens.0.cClassTrib", "itens.0.cClassTrib"),
                "base de cálculo": ("itens.0.baseCalculo", "itens.0.baseCalculo"),
            },
            result_field_mapping={
                "base de cálculo IBS/CBS": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.vBC",
                    "objetos.0.tribCalc.vBC",
                ),
                "IBS": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.vIBS",
                    "objetos.0.tribCalc.vIBSSN",
                ),
                "CBS": (
                    "objetos.0.tribCalc.IBSCBS.gIBSCBS.gCBS.vCBS",
                    "objetos.0.tribCalc.vCBSSN",
                ),
            },
            parent=self,
        )
        if simulation_service is not None:
            self._simulation_controller = SimulationController(
                self.simulation_view, self.result_view, simulation_service, parent=self
            )
        else:
            self._simulation_controller = None
        self.history_view.duplicate_requested.connect(self._duplicate_scenario)
        self.history_view.compare_requested.connect(self._compare_scenarios)
        self._scenario_controller.scenario_ready.connect(
            lambda _scenario: tabs.setCurrentWidget(self.scenario_view)
        )
        self._scenario_controller.simulation_requested.connect(self._simulate_scenario)
        if self._simulation_controller is not None:
            self._simulation_controller.simulation_completed.connect(self._on_simulation_completed)
        else:
            self.scenario_view.simulate_button.setEnabled(False)
        self._readiness_timer = QTimer(self)
        self._readiness_timer.setInterval(3000)
        self._readiness_timer.timeout.connect(self._check_engine_readiness)
        self._readiness_timer.start()
        QTimer.singleShot(0, self._check_engine_readiness)

    def _check_engine_readiness(self) -> None:
        for regime, client in self._clients.items():
            if regime in self._pending_engine_checks:
                continue
            worker = EngineReadinessWorker(regime, client)
            worker.signals.checked.connect(self._on_engine_readiness_checked)
            self._pending_engine_checks.add(regime)
            self._readiness_workers[regime] = worker
            self._readiness_pool.start(worker)

    def _on_engine_readiness_checked(self, regime: Regime, result: object) -> None:
        self._pending_engine_checks.discard(regime)
        self._readiness_workers.pop(regime, None)
        if isinstance(result, EngineMetadata):
            self.simulation_view.set_engine_readiness(
                regime, True, f"pronto para uso (versão {result.release})"
            )
            return
        if isinstance(result, EngineCallError) and result.state is AttemptState.CONTRACT_ERROR:
            message = "versão incompatível; confira a instalação do motor"
        else:
            message = "aguardando inicialização do serviço local…"
        self.simulation_view.set_engine_readiness(regime, False, message)

    def _create_theme_menu(self) -> None:
        theme_button = QToolButton(self.tabs)
        theme_button.setText("Exibir")
        theme_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        theme_menu = QMenu(theme_button)
        theme_button.setMenu(theme_menu)
        self.tabs.setCornerWidget(theme_button, Qt.Corner.TopRightCorner)

        themes = QActionGroup(self)
        themes.setExclusive(True)
        current = self._theme_settings.value("theme", "system")
        choices = (("system", "Sistema"), ("light", "Claro"), ("dark", "Escuro"))
        for theme_id, label in choices:
            action = QAction(label, self, checkable=True)
            action.setData(theme_id)
            action.setChecked(current == theme_id)
            themes.addAction(action)
            theme_menu.addAction(action)
        themes.triggered.connect(self._set_theme)
        self._apply_theme(current)

    def _set_theme(self, action: QAction) -> None:
        theme = str(action.data())
        self._theme_settings.setValue("theme", theme)
        self._apply_theme(theme)

    def _apply_theme(self, theme: str) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if theme == "dark":
            app.setStyleSheet(
                "QWidget { background-color: #202124; color: #e8eaed; }"
                "QLabel, QCheckBox, QRadioButton { color: #e8eaed; }"
                "QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QDateEdit, "
                "QTableView, QTreeView { background-color: #292a2d; color: #e8eaed; "
                "border: 1px solid #5f6368; selection-background-color: #365f91; }"
                "QLineEdit::placeholder { color: #b8c0cc; }"
                "QPushButton { background-color: #34363a; border: 1px solid #5f6368; "
                "padding: 5px; } QPushButton:hover { background-color: #45474b; }"
                "QTabBar::tab { background: #303134; padding: 7px 12px; }"
                "QTabBar::tab:selected { background: #45474b; }"
                "QMenuBar, QMenu, QToolTip { background-color: #292a2d; color: #f1f3f4; }"
                "QHeaderView::section { background: #34363a; color: #f1f3f4; "
                "border: 1px solid #5f6368; padding: 4px; }"
            )
        else:
            app.setStyleSheet("")
        if hasattr(self, "simulation_view"):
            self.simulation_view.apply_theme(theme)
        if hasattr(self, "result_view"):
            self.result_view.apply_theme(theme)

    def _on_process_error(self, engine_name: str, message: str) -> None:
        self.simulation_view.status.setText(f"{engine_name}: {message}")

    def _on_simulation_completed(self, _simulation) -> None:
        self._history_controller.refresh()
        self.simulation_page.setCurrentWidget(self.result_view)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._process_manager.stop_owned_processes()
        for client in self._clients.values():
            close = getattr(client, "close", None)
            if close is not None:
                close()
        super().closeEvent(event)

    def _duplicate_scenario(self, simulation_id) -> None:
        self._scenario_controller.duplicate(simulation_id)

    def _compare_scenarios(self, simulation_ids) -> None:
        self._comparison_controller.compare(simulation_ids)
        self.tabs.setCurrentWidget(self.comparison_view)

    def _simulate_scenario(self, scenario) -> None:
        if self._simulation_controller is None:
            self.scenario_view.status.setText("Nenhum adaptador HTTP de motor está configurado.")
            return
        self._simulation_controller.load_scenario(scenario)
        self.tabs.setCurrentWidget(self.simulation_view.parentWidget())
