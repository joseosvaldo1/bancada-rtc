from decimal import Decimal

import pytest

from bancada_rtc.infrastructure.api_clients.contract_serialization import (
    serialize_contract_json,
    serialize_json_preserving_decimals,
)


def test_serialization_preserves_exact_decimal_number() -> None:
    result = serialize_contract_json(
        {"itens": [{"baseCalculo": Decimal("12345678901234567890.00100")}]},
        {"itens[].baseCalculo": "number"},
    )

    assert result == '{"itens":[{"baseCalculo":12345678901234567890.00100}]}'


def test_serialization_requires_decimal_encoding() -> None:
    with pytest.raises(ValueError, match="schema não definiu"):
        serialize_contract_json({"amount": Decimal("1.2")})


def test_editor_serialization_preserves_nested_decimal_numbers() -> None:
    payload = {"itens": [{"baseCalculo": Decimal("100.00")}]}

    assert serialize_json_preserving_decimals(payload) == '{"itens":[{"baseCalculo":100.00}]}'


def test_serialization_rejects_binary_float() -> None:
    with pytest.raises(TypeError, match="float binário"):
        serialize_contract_json({"amount": 0.1})
