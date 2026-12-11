"""HTTP adapter for the verified Regime Regular 1.7.3 contract."""

from __future__ import annotations

from copy import deepcopy
from datetime import date, datetime
from typing import Any

import httpx

from bancada_rtc.configuration import EngineSettings, HttpTimeouts
from bancada_rtc.domain.errors import (
    EngineCallError,
    FieldIssue,
    FiscalRejectionError,
    InputValidationError,
)
from bancada_rtc.domain.value_objects import (
    AttemptState,
    CompletionState,
    EngineMetadata,
    ensure_json_object,
    require_date,
)
from bancada_rtc.infrastructure.api_clients.http_engine_client import (
    ContractResponse,
    HttpContract,
    HttpEngineClient,
)

_RELEASE = "1.7.3"
_CONTRACT_VERSION = "1.7.3/OpenAPI-3.1.0"
_SIMULATION_PATH = "/calculadora/observabilidade/regime-geral"
_VERSION_PATH = "/calculadora/dados-abertos/versao"


class RegularClient(HttpEngineClient):
    """Calls the release-pinned observable Regime Regular endpoint."""

    def __init__(
        self,
        settings: EngineSettings,
        timeouts: HttpTimeouts | None = None,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        contract = HttpContract(
            release=_RELEASE,
            openapi_version="3.1.0",
            simulation_path=_SIMULATION_PATH,
            version_path=_VERSION_PATH,
            request_builder=_build_request,
            metadata_decoder=_decode_metadata,
            decimal_fields={
                "itens[].baseCalculo": "number",
                "itens[].quantidade": "number",
                "itens[].aliquotasNominais.cbs": "number",
                "itens[].aliquotasNominais.ibsEstadual": "number",
                "itens[].aliquotasNominais.ibsMunicipal": "number",
            },
            response_decoder=_decode_response,
        )
        super().__init__(settings, timeouts or HttpTimeouts(), contract, transport)


def _build_request(operation_date: date, input_data: dict[str, Any]) -> dict[str, Any]:
    require_date(operation_date)
    payload = ensure_json_object(input_data)
    issues: list[FieldIssue] = []
    items = payload.get("itens")
    if payload.get("tpDoc") != 55:
        issues.append(FieldIssue("tpDoc", "Use 55 para uma NF-e."))
    if not isinstance(payload.get("id"), str) or not payload["id"].strip():
        issues.append(FieldIssue("id", "Informe o identificador da operação."))
    if not isinstance(payload.get("versao"), str) or not payload["versao"].strip():
        issues.append(FieldIssue("versao", "Informe a versão do payload do motor."))
    if not isinstance(payload.get("municipio"), int):
        issues.append(FieldIssue("municipio", "Informe o código IBGE do município."))
    if not isinstance(items, list) or len(items) != 1:
        issues.append(FieldIssue("itens", "Informe exatamente um item."))
    else:
        item = items[0]
        if not isinstance(item, dict):
            issues.append(FieldIssue("itens[0]", "O item deve ser um objeto JSON."))
        else:
            for field in ("numero", "cst", "cClassTrib", "ncm"):
                if field not in item or item[field] in (None, ""):
                    issues.append(FieldIssue(f"itens[0].{field}", "Campo obrigatório."))
            if "dhFatoGerador" not in payload:
                issues.append(FieldIssue("dhFatoGerador", "Informe a data e hora do fato gerador."))
            else:
                try:
                    instant = datetime.fromisoformat(str(payload["dhFatoGerador"]))
                    if instant.tzinfo is None or instant.date() != operation_date:
                        raise ValueError
                except ValueError:
                    issues.append(
                        FieldIssue(
                            "dhFatoGerador",
                            "Informe data/hora ISO 8601 com fuso, na data selecionada.",
                        )
                    )
            if operation_date.year >= 2027 and not isinstance(item.get("aliquotasNominais"), dict):
                issues.append(
                    FieldIssue(
                        "itens[0].aliquotasNominais",
                        "Informe as alíquotas nominais exigidas pelo motor a partir de 2027.",
                    )
                )
            elif operation_date.year < 2027 and "aliquotasNominais" in item:
                issues.append(
                    FieldIssue(
                        "itens[0].aliquotasNominais",
                        "O motor não aceita alíquotas nominais antes de 2027.",
                    )
                )
    if issues:
        raise InputValidationError(issues)
    return deepcopy(payload)


def _decode_metadata(payload: dict[str, Any]) -> EngineMetadata:
    version = payload.get("versaoApp")
    if not isinstance(version, str) or not version:
        raise ValueError("versaoApp ausente")
    return EngineMetadata(
        release=version,
        contract_version=_CONTRACT_VERSION,
        application_version=version,
        database_version=_optional_text(payload.get("versaoDb")),
        environment=_optional_text(payload.get("ambiente")),
        verified=version == _RELEASE,
    )


def _decode_response(
    response: httpx.Response,
    request_payload: str,
    metadata: EngineMetadata,
) -> ContractResponse:
    del request_payload
    body = response.json()
    if not isinstance(body, dict) or not isinstance(body.get("objetos"), list):
        raise ValueError("Resposta sem lista de objetos")
    items = body["objetos"]
    if len(items) != 1 or not isinstance(items[0], dict):
        raise ValueError("Resposta não corresponde a um item")
    state = items[0].get("estadoItem")
    errors = items[0].get("erros", [])
    if state == "INCONSISTENCIA_ENTRADA":
        raise FiscalRejectionError(_item_error_message(errors))
    if state == "FALHA_TECNICA":
        raise EngineCallError(_item_error_message(errors), AttemptState.UNAVAILABLE)
    if state == "NAO_IMPLEMENTADO":
        raise EngineCallError(_item_error_message(errors), AttemptState.CONTRACT_ERROR)
    if state not in {"CALCULADO", "CALCULO_SIMULADO"}:
        raise ValueError("estadoItem não reconhecido")
    warnings = state == "CALCULO_SIMULADO" or bool(
        response.headers.get("x-warning-dados-simulados")
    )
    completion = CompletionState.COMPLETED_WITH_WARNINGS if warnings else CompletionState.COMPLETED
    return ContractResponse(completion, metadata)


def _item_error_message(errors: Any) -> str:
    if isinstance(errors, list) and errors:
        return (
            "; ".join(
                str(error.get("detail") or error.get("title") or error)
                for error in errors
                if isinstance(error, dict)
            )
            or "O motor não concluiu o cálculo do item."
        )
    return "O motor não concluiu o cálculo do item."


def _optional_text(value: Any) -> str | None:
    return value if isinstance(value, str) else None
