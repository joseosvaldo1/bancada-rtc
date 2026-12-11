import json
from datetime import date
from decimal import Decimal

import httpx
import pytest

from bancada_rtc.configuration import EngineSettings, HttpTimeouts
from bancada_rtc.domain.errors import EngineCallError, FiscalRejectionError, InputValidationError
from bancada_rtc.domain.value_objects import AttemptState, CompletionState
from bancada_rtc.infrastructure.api_clients.regular_client import RegularClient


def test_regular_client_sends_confirmed_contract_and_verified_version() -> None:
    payload = {
        "id": "bancada-rtc-regular-demo-001",
        "versao": "1.0.0",
        "dhFatoGerador": "2027-03-10T10:00:00-03:00",
        "municipio": 4314902,
        "uf": "RS",
        "tpDoc": 55,
        "itens": [
            {
                "numero": 1,
                "ncm": "10063021",
                "cst": "200",
                "cClassTrib": "200003",
                "baseCalculo": Decimal("100.00"),
                "quantidade": 20,
                "unidade": "KG",
                "aliquotasNominais": {
                    "cbs": Decimal("8.8"),
                    "ibsEstadual": Decimal("0.05"),
                    "ibsMunicipal": Decimal("0.05"),
                },
            }
        ],
    }

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            assert request.url.path == "/api/calculadora/dados-abertos/versao"
            return httpx.Response(
                200,
                json={"versaoApp": "1.7.3", "versaoDb": "V0074", "ambiente": "offline"},
            )
        assert request.method == "POST"
        assert request.url.path == "/api/calculadora/observabilidade/regime-geral"
        sent = json.loads(request.content, parse_float=Decimal)
        assert sent == payload
        return httpx.Response(
            200,
            headers={"x-warning-dados-simulados": "1"},
            json={"objetos": [{"nObj": 1, "estadoItem": "CALCULO_SIMULADO", "tribCalc": {}}]},
        )

    client = RegularClient(
        EngineSettings("http://localhost:8080/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    try:
        result = client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()

    assert result.completion_state is CompletionState.COMPLETED_WITH_WARNINGS
    assert result.metadata.release == "1.7.3"
    assert result.metadata.application_version == "1.7.3"
    assert result.metadata.database_version == "V0074"
    assert result.metadata.environment == "offline"
    assert result.metadata.verified is True
    assert result.request_payload.find('"baseCalculo":100.00') >= 0
    assert result.metadata.contract_version == "1.7.3/OpenAPI-3.1.0"


@pytest.mark.parametrize("status", [400, 500])
def test_regular_client_classifies_global_http_failures(status) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"versaoApp": "1.7.3"})
        return httpx.Response(
            status, json={"title": "Falha de exemplo", "detail": "payload inválido"}
        )

    client = RegularClient(
        EngineSettings("http://localhost:8080/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    payload = {
        "id": "fixture",
        "versao": "1.0.0",
        "dhFatoGerador": "2027-03-10T10:00:00-03:00",
        "municipio": 4314902,
        "tpDoc": 55,
        "itens": [
            {
                "numero": 1,
                "ncm": "10063021",
                "cst": "200",
                "cClassTrib": "200003",
                "aliquotasNominais": {},
            }
        ],
    }
    try:
        with pytest.raises(EngineCallError) as error:
            client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()

    expected = AttemptState.CONTRACT_ERROR if status == 400 else AttemptState.UNAVAILABLE
    assert error.value.state is expected


def test_regular_client_classifies_http_422_as_fiscal_rejection() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, json={"versaoApp": "1.7.3"})
        return httpx.Response(
            422,
            json={"title": "Validação fiscal", "detail": "Classificação incompatível"},
        )

    client = RegularClient(
        EngineSettings("http://localhost:8080/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    payload = {
        "id": "fixture",
        "versao": "1.0.0",
        "dhFatoGerador": "2027-03-10T10:00:00-03:00",
        "municipio": 4314902,
        "tpDoc": 55,
        "itens": [
            {
                "numero": 1,
                "ncm": "10063021",
                "cst": "200",
                "cClassTrib": "200003",
                "aliquotasNominais": {},
            }
        ],
    }
    try:
        with pytest.raises(FiscalRejectionError, match="Classificação incompatível"):
            client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()


def test_regular_client_rejects_wrong_release_before_posting() -> None:
    methods = []

    def handler(request: httpx.Request) -> httpx.Response:
        methods.append(request.method)
        return httpx.Response(200, json={"versaoApp": "2.0.0"})

    client = RegularClient(
        EngineSettings("http://localhost:8080/api", None, None, None),
        HttpTimeouts(),
        httpx.MockTransport(handler),
    )
    payload = {
        "id": "fixture",
        "versao": "1.0.0",
        "dhFatoGerador": "2027-03-10T10:00:00-03:00",
        "municipio": 4314902,
        "tpDoc": 55,
        "itens": [
            {
                "numero": 1,
                "ncm": "10063021",
                "cst": "200",
                "cClassTrib": "200003",
                "aliquotasNominais": {},
            }
        ],
    }
    try:
        with pytest.raises(EngineCallError) as error:
            client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()

    assert error.value.state is AttemptState.CONTRACT_ERROR
    assert methods == ["GET"]


def test_regular_client_rejects_multiple_items_before_network_call() -> None:
    transport = httpx.MockTransport(lambda _request: pytest.fail("request should not be sent"))
    client = RegularClient(
        EngineSettings("http://localhost:8080/api", None, None, None),
        HttpTimeouts(),
        transport,
    )
    payload = {
        "id": "fixture",
        "versao": "1.0.0",
        "dhFatoGerador": "2027-03-10T10:00:00-03:00",
        "municipio": 4314902,
        "tpDoc": 55,
        "itens": [{"numero": 1}, {"numero": 2}],
    }
    try:
        with pytest.raises(InputValidationError) as error:
            client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()

    assert any(issue.field == "itens" for issue in error.value.issues)
