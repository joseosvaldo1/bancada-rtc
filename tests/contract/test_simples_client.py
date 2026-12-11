import json
from datetime import date

import httpx
import pytest

from bancada_rtc.configuration import EngineSettings, HttpTimeouts
from bancada_rtc.domain.errors import EngineCallError, FiscalRejectionError, InputValidationError
from bancada_rtc.domain.value_objects import AttemptState, CompletionState
from bancada_rtc.infrastructure.api_clients.simples_client import SimplesClient


def test_simples_client_uses_openapi_example_and_verified_version() -> None:
    payload = {
        "id": "bancada-rtc-simples-demo-001",
        "versao": "3.0.0",
        "data": "2027-03-15",
        "tpDoc": "55",
        "CRT": "1",
        "aliquotasEfetivas": {
            "fatorR": True,
            "impedimentoSublimite": False,
            "anexoI": {"pCBSSN": "1.1612", "pIBSSN": "0.0129"},
        },
        "itens": [
            {
                "numero": 1,
                "cAtivSN": "01",
                "cClassTrib": "000001",
                "ncm": "22030000",
                "baseCalculo": "1000.00",
                "valorImpostoSeletivo": "0.00",
            }
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            assert request.url.path == "/api/versao"
            return httpx.Response(
                200,
                json={
                    "versaoApp": "1.0.2",
                    "versaoDb": "V0074",
                    "ambiente": "offline",
                    "arquivoDb": "calculadora-pro.db",
                },
            )
        assert request.method == "POST"
        assert request.url.path == (
            "/api/calculadora/observabilidade/simples-nacional/nao-assistido"
        )
        assert json.loads(request.content) == payload
        return httpx.Response(
            200,
            json={"objetos": [{"nObj": 1, "estadoItem": "CALCULADO", "tribCalc": {}}]},
        )

    client = SimplesClient(
        EngineSettings("http://localhost:8082/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    try:
        result = client.simulate(date(2027, 3, 15), payload)
    finally:
        client.close()

    assert result.completion_state is CompletionState.COMPLETED
    assert result.metadata.release == "1.0.2"
    assert result.metadata.application_version == "1.0.2"
    assert result.metadata.database_version == "V0074"
    assert result.metadata.environment == "offline"
    assert result.metadata.verified is True
    assert '"baseCalculo":"1000.00"' in result.request_payload
    assert result.metadata.contract_version == "1.0.2/OpenAPI-3.1.0"


def _payload() -> dict:
    return {
        "id": "bancada-rtc-simples-demo-001",
        "versao": "3.0.0",
        "data": "2027-03-15",
        "tpDoc": "55",
        "CRT": "1",
        "aliquotasEfetivas": {
            "fatorR": True,
            "impedimentoSublimite": False,
            "anexoI": {"pCBSSN": "1.1612", "pIBSSN": "0.0129"},
        },
        "itens": [
            {
                "numero": 1,
                "cAtivSN": "01",
                "cClassTrib": "000001",
                "ncm": "22030000",
                "baseCalculo": "1000.00",
                "valorImpostoSeletivo": "0.00",
            }
        ],
    }


@pytest.mark.parametrize("status", [400, 500])
def test_simples_client_classifies_global_http_failures(status) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"versaoApp": "1.0.2"})
        return httpx.Response(status, json={"title": "Falha", "detail": "payload inválido"})

    client = SimplesClient(
        EngineSettings("http://localhost:8082/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(EngineCallError) as error:
            client.simulate(date(2027, 3, 15), _payload())
    finally:
        client.close()

    expected = AttemptState.CONTRACT_ERROR if status == 400 else AttemptState.UNAVAILABLE
    assert error.value.state is expected


@pytest.mark.parametrize("state", ["INCONSISTENCIA_ENTRADA", "NAO_CALCULADO"])
def test_simples_client_distinguishes_item_rejection(state) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"versaoApp": "1.0.2"})
        return httpx.Response(
            200,
            json={
                "objetos": [
                    {
                        "nObj": 1,
                        "estadoItem": state,
                        "erros": [{"title": "NCM inválida", "detail": "NCM sem classificação"}],
                    }
                ]
            },
        )

    client = SimplesClient(
        EngineSettings("http://localhost:8082/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    try:
        with pytest.raises(FiscalRejectionError, match="NCM sem classificação"):
            client.simulate(date(2027, 3, 15), _payload())
    finally:
        client.close()


def test_simples_client_marks_resolved_rate_warnings() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"versaoApp": "1.0.2"})
        return httpx.Response(
            200,
            json={
                "resolucaoAliquotas": {"avisos": ["Alíquota informada pelo contribuinte"]},
                "objetos": [{"nObj": 1, "estadoItem": "CALCULADO", "tribCalc": {}}],
            },
        )

    client = SimplesClient(
        EngineSettings("http://localhost:8082/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    try:
        result = client.simulate(date(2027, 3, 15), _payload())
    finally:
        client.close()

    assert result.completion_state is CompletionState.COMPLETED_WITH_WARNINGS


def test_simples_client_validates_one_item_and_nfe_date() -> None:
    transport = httpx.MockTransport(lambda _request: pytest.fail("request should not be sent"))
    client = SimplesClient(
        EngineSettings("http://localhost:8082/api", None, None, None),
        HttpTimeouts(),
        transport,
    )
    payload = _payload()
    payload["data"] = "2027-03-14"
    try:
        with pytest.raises(InputValidationError) as error:
            client.simulate(date(2027, 3, 15), payload)
    finally:
        client.close()

    assert any(issue.field == "data" for issue in error.value.issues)
