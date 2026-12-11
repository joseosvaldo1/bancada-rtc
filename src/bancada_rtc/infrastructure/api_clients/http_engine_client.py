"""Contract-configured HTTP client shared by regime-specific adapters."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

from bancada_rtc.configuration import EngineSettings, HttpTimeouts
from bancada_rtc.domain.errors import EngineCallError, FiscalRejectionError
from bancada_rtc.domain.value_objects import AttemptState, CompletionState, EngineMetadata
from bancada_rtc.infrastructure.api_clients.contract_serialization import serialize_contract_json


@dataclass(frozen=True, slots=True)
class ContractResponse:
    completion_state: CompletionState
    metadata: EngineMetadata


@dataclass(frozen=True, slots=True)
class HttpEngineResult:
    request_payload: str
    response_payload: str
    completion_state: CompletionState
    metadata: EngineMetadata


@dataclass(frozen=True, slots=True)
class HttpContract:
    release: str
    openapi_version: str
    simulation_path: str
    version_path: str
    request_builder: Callable[[date, dict[str, Any]], dict[str, Any]]
    metadata_decoder: Callable[[dict[str, Any]], EngineMetadata]
    decimal_fields: dict[str, str]
    response_decoder: Callable[[httpx.Response, str, EngineMetadata], ContractResponse]


class HttpEngineClient:
    def __init__(
        self,
        settings: EngineSettings,
        timeouts: HttpTimeouts,
        contract: HttpContract,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        if not settings.is_configured:
            raise ValueError("Configure a URL base local confirmada para o motor.")
        self._base_url = settings.base_url.rstrip("/")
        self._contract = contract
        self._client = httpx.Client(
            base_url=self._base_url,
            timeout=httpx.Timeout(
                connect=timeouts.connect_seconds,
                read=timeouts.read_seconds,
                write=timeouts.write_seconds,
                pool=timeouts.pool_seconds,
            ),
            transport=transport,
        )

    def verify_metadata(self) -> EngineMetadata:
        try:
            response = self._client.get(self._contract.version_path)
            response.raise_for_status()
            value = response.json()
        except httpx.TimeoutException as error:
            raise EngineCallError(
                "Tempo limite ao consultar a versão do motor.", AttemptState.TIMEOUT
            ) from error
        except (httpx.HTTPError, ValueError) as error:
            raise EngineCallError(
                "Não foi possível verificar a versão do motor.", AttemptState.UNAVAILABLE
            ) from error
        if not isinstance(value, dict):
            raise EngineCallError(
                "Resposta de versão incompatível com o contrato.", AttemptState.CONTRACT_ERROR
            )
        try:
            metadata = self._contract.metadata_decoder(value)
        except (KeyError, TypeError, ValueError) as error:
            raise EngineCallError(
                "Versão do motor ausente ou incompatível com a release configurada.",
                AttemptState.CONTRACT_ERROR,
            ) from error
        if not metadata.verified:
            raise EngineCallError(
                "A versão retornada pelo motor não corresponde à release configurada.",
                AttemptState.CONTRACT_ERROR,
            )
        return metadata

    def simulate(self, operation_date: date, input_data: dict[str, Any]) -> HttpEngineResult:
        body = self._contract.request_builder(operation_date, input_data)
        request_payload = serialize_contract_json(body, self._contract.decimal_fields)
        try:
            metadata = self.verify_metadata()
            response = self._client.post(
                self._contract.simulation_path,
                content=request_payload,
                headers={"Content-Type": "application/json"},
            )
        except httpx.TimeoutException as error:
            raise EngineCallError(
                "O motor excedeu o tempo limite configurado.", AttemptState.TIMEOUT
            ) from error
        except httpx.ConnectError as error:
            raise EngineCallError("O motor está indisponível.", AttemptState.UNAVAILABLE) from error
        except httpx.HTTPError as error:
            raise EngineCallError(
                "Falha de comunicação com o motor.", AttemptState.UNAVAILABLE
            ) from error

        if response.status_code >= 500:
            raise EngineCallError(
                "O motor respondeu com erro de serviço.", AttemptState.UNAVAILABLE
            )
        if response.status_code == 422:
            raise FiscalRejectionError(_problem_message(response))
        if response.status_code == 400:
            raise EngineCallError(_problem_message(response), AttemptState.CONTRACT_ERROR)
        try:
            decoded = self._contract.response_decoder(response, request_payload, metadata)
        except FiscalRejectionError:
            raise
        except (KeyError, TypeError, ValueError) as error:
            raise EngineCallError(
                "Resposta incompatível com o contrato confirmado.", AttemptState.CONTRACT_ERROR
            ) from error
        return HttpEngineResult(
            request_payload=request_payload,
            response_payload=response.text,
            completion_state=decoded.completion_state,
            metadata=decoded.metadata,
        )

    def close(self) -> None:
        self._client.close()


def _problem_message(response: httpx.Response) -> str:
    try:
        payload = response.json()
    except ValueError:
        return f"O motor rejeitou a requisição (HTTP {response.status_code})."
    if isinstance(payload, dict):
        return str(payload.get("detail") or payload.get("title") or payload)
    return f"O motor rejeitou a requisição (HTTP {response.status_code})."
