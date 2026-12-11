"""Application composition and startup configuration."""

from __future__ import annotations

from bancada_rtc.application.engine_registry import ConfiguredEngineRegistry
from bancada_rtc.application.simulation_service import SimulationService
from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.value_objects import Regime
from bancada_rtc.infrastructure.api_clients.regular_client import RegularClient
from bancada_rtc.infrastructure.api_clients.simples_client import SimplesClient
from bancada_rtc.infrastructure.persistence.history_repository import SQLiteHistoryRepository
from bancada_rtc.infrastructure.persistence.sqlite_connection import SQLiteConnectionFactory
from bancada_rtc.presentation.main_window import MainWindow


def build_main_window() -> MainWindow:
    settings = AppSettings.from_environment()
    connections = SQLiteConnectionFactory()
    connections.migrate()
    repository = SQLiteHistoryRepository(connections)
    clients = {}
    if settings.regular.is_configured:
        clients[Regime.REGIME_REGULAR] = RegularClient(settings.regular, settings.timeouts)
    if settings.simples.is_configured:
        clients[Regime.SIMPLES_NACIONAL] = SimplesClient(settings.simples, settings.timeouts)
    registry = ConfiguredEngineRegistry(settings, clients)
    simulation_service = SimulationService(registry, repository)
    return MainWindow(repository, settings, simulation_service, clients)
