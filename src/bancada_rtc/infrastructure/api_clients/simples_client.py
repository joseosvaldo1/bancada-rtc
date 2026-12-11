"""HTTP adapter for the verified Simples Nacional 1.0.2 contract."""

from __future__ import annotations

from copy import deepcopy
from datetime import date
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

_RELEASE = "1.0.2"
_CONTRACT_VERSION = "1.0.2/OpenAPI-3.1.0"
_SIMULATION_PATH = "/calculadora/observabilidade/simples-nacional/nao-assistido"
_VERSION_PATH = "/versao"
_ANNEXES = ("anexoI", "anexoII", "anexoIII", "anexoIV", "anexoV")
_DECIMAL_FIELDS = {
    "itens[].baseCalculo": "string",
    "itens[].valorImpostoSeletivo": "string",
    **{
        f"aliquotasEfetivas.{annex}.{field}": "string"
        for annex in _ANNEXES
        for field in ("pCBSSN", "pIBSSN")
    },
    **{
        f"aliquotasEfetivas.{annex}.semRedistribuicaoISS.{field}": "string"
        for annex in ("anexoIII", "anexoIV", "anexoV")
        for field in ("pCBSSN", "pIBSSN")
    },
}


class SimplesClient(HttpEngineClient):
    """Calls the non-assisted endpoint for a single NF-e 55 item."""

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
            decimal_fields=_DECIMAL_FIELDS,
            response_decoder=_decode_response,
        )
        super().__init__(settings, timeouts or HttpTimeouts(), contract, transport)


def _build_request(operation_date: date, input_data: dict[str, Any]) -> dict[str, Any]:
    require_date(operation_date)
    payload = ensure_json_object(input_data)
    issues: list[FieldIssue] = []
    items = payload.get("itens")
    if payload.get("tpDoc") != "55":
        issues.append(FieldIssue("tpDoc", 'Use "55" para uma NF-e.'))
    if not isinstance(payload.get("id"), str) or not payload["id"].strip():
        issues.append(FieldIssue("id", "Informe o identificador da operação."))
    if not isinstance(payload.get("versao"), str) or not payload["versao"].strip():
        issues.append(FieldIssue("versao", "Informe a versão do payload do motor."))
    if payload.get("data") != operation_date.isoformat():
        issues.append(FieldIssue("data", "A data deve corresponder à data selecionada."))
    if payload.get("CRT") not in {"1", "2", "4"}:
        issues.append(FieldIssue("CRT", "Informe um CRT do Simples Nacional (1, 2 ou 4)."))
    aliquotas = payload.get("aliquotasEfetivas")
    if not isinstance(aliquotas, dict):
        issues.append(FieldIssue("aliquotasEfetivas", "Informe as alíquotas efetivas do período."))
    if not isinstance(items, list) or len(items) != 1:
        issues.append(FieldIssue("itens", "Informe exatamente um item."))
    else:
        item = items[0]
        if not isinstance(item, dict):
            issues.append(FieldIssue("itens[0]", "O item deve ser um objeto JSON."))
        else:
            for field in ("numero", "cAtivSN", "cClassTrib", "ncm", "baseCalculo"):
                if field not in item or item[field] in (None, ""):
                    issues.append(FieldIssue(f"itens[0].{field}", "Campo obrigatório."))
            if "valorImpostoSeletivo" not in item:
                issues.append(
                    FieldIssue(
                        "itens[0].valorImpostoSeletivo",
                        'Informe o valor do IS como "0.00" quando não houver IS.',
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
    if state in {"INCONSISTENCIA_ENTRADA", "NAO_CALCULADO"}:
        raise FiscalRejectionError(_item_error_message(errors, items[0].get("motivoEstado")))
    if state == "FALHA_TECNICA":
        raise EngineCallError(_item_error_message(errors), AttemptState.UNAVAILABLE)
    if state == "NAO_IMPLEMENTADO":
        raise EngineCallError(_item_error_message(errors), AttemptState.CONTRACT_ERROR)
    if state != "CALCULADO":
        raise ValueError("estadoItem não reconhecido")
    completion = (
        CompletionState.COMPLETED_WITH_WARNINGS
        if _contains_warnings(body)
        else CompletionState.COMPLETED
    )
    return ContractResponse(completion, metadata)


def _contains_warnings(value: Any) -> bool:
    if isinstance(value, dict):
        for key, child in value.items():
            if key.lower() in {"avisos", "warnings"} and child:
                return True
            if _contains_warnings(child):
                return True
    elif isinstance(value, list):
        return any(_contains_warnings(child) for child in value)
    return False


def _item_error_message(errors: Any, reason: Any = None) -> str:
    if isinstance(errors, list) and errors:
        details = "; ".join(
            str(error.get("detail") or error.get("title") or error)
            for error in errors
            if isinstance(error, dict)
        )
        if details:
            return details
    if isinstance(reason, dict):
        return str(reason.get("descricao") or reason.get("detail") or reason)
    if reason:
        return str(reason)
    return "O motor não concluiu o cálculo do item."


def _optional_text(value: Any) -> str | None:
    return value if isinstance(value, str) else None
