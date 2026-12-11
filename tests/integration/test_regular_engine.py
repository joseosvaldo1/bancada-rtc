import json
import os
from datetime import date
from decimal import Decimal

import pytest

from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.value_objects import CompletionState
from bancada_rtc.infrastructure.api_clients.regular_client import RegularClient

pytestmark = pytest.mark.skipif(
    os.getenv("RTC_RUN_ENGINE_SMOKE") != "1",
    reason="Configure os motores locais e defina RTC_RUN_ENGINE_SMOKE=1 para smoke tests.",
)


def test_regular_engine_calculates_fictional_one_item_nfe() -> None:
    settings = AppSettings.from_environment()
    client = RegularClient(settings.regular, settings.timeouts)
    payload = {
        "id": "bancada-rtc-regular-smoke-001",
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
    try:
        result = client.simulate(date(2027, 3, 10), payload)
    finally:
        client.close()

    assert result.metadata.verified is True
    assert result.metadata.release == "1.7.3"
    assert result.metadata.environment == "offline"
    assert result.completion_state is CompletionState.COMPLETED_WITH_WARNINGS
    assert '"estadoItem":"CALCULO_SIMULADO"' in result.response_payload
    assert "memoriaCalculo" in result.response_payload
    assert _has_positive_tax(result.response_payload), result.response_payload


def _has_positive_tax(response_payload: str) -> bool:
    tax_fields = {"vCBS", "vIBS", "vIBSUF", "vIBSMun", "vIBSSN", "vCBSSN", "vIS"}
    response = json.loads(response_payload, parse_float=Decimal)

    def visit(value: object) -> bool:
        if isinstance(value, dict):
            for key, child in value.items():
                if key in tax_fields and isinstance(child, (str, int, Decimal)):
                    if Decimal(str(child)) > 0:
                        return True
                if isinstance(child, (dict, list)) and visit(child):
                    return True
        elif isinstance(value, list):
            return any(visit(child) for child in value)
        return False

    return visit(response)
