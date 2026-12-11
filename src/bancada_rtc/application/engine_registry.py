"""Engine registry that reports missing local configuration without guessing URLs."""

from __future__ import annotations

from bancada_rtc.application.ports import EngineClient
from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.errors import EngineCallError
from bancada_rtc.domain.value_objects import AttemptState, Regime


class ConfiguredEngineRegistry:
    def __init__(self, settings: AppSettings, clients: dict[Regime, EngineClient]) -> None:
        self._settings = settings
        self._clients = clients

    def client_for(self, regime: Regime) -> EngineClient:
        engine_settings = (
            self._settings.regular if regime is Regime.REGIME_REGULAR else self._settings.simples
        )
        client = self._clients.get(regime)
        if not engine_settings.is_configured or client is None:
            raise EngineCallError(
                f"Motor {regime.value} não configurado. Informe a URL local e valide o Swagger.",
                AttemptState.UNAVAILABLE,
            )
        return client
