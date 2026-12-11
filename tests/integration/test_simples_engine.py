import json
import os
from datetime import date
from decimal import Decimal

import pytest

from bancada_rtc.configuration import AppSettings
from bancada_rtc.domain.value_objects import CompletionState
from bancada_rtc.infrastructure.api_clients.simples_client import SimplesClient

pytestmark = pytest.mark.skipif(
    os.getenv("RTC_RUN_ENGINE_SMOKE") != "1",
    reason="Configure os motores locais e defina RTC_RUN_ENGINE_SMOKE=1 para smoke tests.",
)


def test_simples_engine_calculates_fictional_one_item_nfe() -> None:
    settings = AppSettings.from_environment()
    client = SimplesClient(settings.simples, settings.timeouts)
    payload = {
        "id": "bancada-rtc-simples-smoke-001",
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
    try:
        result = client.simulate(date(2027, 3, 15), payload)
    finally:
        client.close()

    assert result.metadata.verified is True
    assert result.metadata.release == "1.0.2"
    assert result.metadata.database_version == "V0074"
    assert result.metadata.environment == "offline"
    assert result.completion_state is CompletionState.COMPLETED
    assert '"estadoItem":"CALCULADO"' in result.response_payload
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
