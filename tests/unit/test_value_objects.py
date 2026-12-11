from decimal import Decimal

import pytest

from bancada_rtc.domain.value_objects import parse_json_object


def test_parse_json_object_preserves_decimal_precision() -> None:
    parsed = parse_json_object('{"amount": 12345678901234567890.123456789}')

    assert parsed["amount"] == Decimal("12345678901234567890.123456789")
    assert isinstance(parsed["amount"], Decimal)


@pytest.mark.parametrize("document", ["[]", "null", "123", '"text"'])
def test_parse_json_object_rejects_non_object_json(document: str) -> None:
    with pytest.raises(TypeError, match="objeto JSON"):
        parse_json_object(document)


def test_parse_json_object_reports_invalid_json_location() -> None:
    with pytest.raises(ValueError, match="linha 1, coluna"):
        parse_json_object('{"amount":')


@pytest.mark.parametrize("number", ["NaN", "Infinity", "-Infinity"])
def test_parse_json_object_rejects_non_finite_numbers(number: str) -> None:
    with pytest.raises(ValueError, match="não aceita"):
        parse_json_object('{"amount":' + number + "}")
