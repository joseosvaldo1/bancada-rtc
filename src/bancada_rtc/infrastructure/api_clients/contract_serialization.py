"""Schema-driven exact Decimal serialization for engine JSON contracts."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any
from uuid import uuid4


def serialize_contract_json(payload: Any, decimal_fields: dict[str, str] | None = None) -> str:
    """Serialize Decimal values as JSON strings or numbers by JSONPath-like field path."""
    encodings = decimal_fields or {}
    marker_prefix = f"__RTC_DECIMAL_{uuid4().hex}_"
    replacements: dict[str, str] = {}

    def visit(value: Any, path: str) -> Any:
        if isinstance(value, Decimal):
            encoding = encodings.get(path)
            if encoding not in {"number", "string"}:
                raise ValueError(f"O schema não definiu a representação decimal de {path}.")
            canonical = format(value, "f")
            if encoding == "string":
                return canonical
            marker = f"{marker_prefix}{len(replacements)}__"
            replacements[marker] = canonical
            return marker
        if isinstance(value, dict):
            return {
                key: visit(item, f"{path}.{key}" if path else key) for key, item in value.items()
            }
        if isinstance(value, list):
            return [visit(item, f"{path}[]") for item in value]
        if isinstance(value, float):
            raise TypeError("Payloads fiscais não podem conter float binário.")
        return value

    encoded = json.dumps(visit(payload, ""), ensure_ascii=False, separators=(",", ":"))
    for marker, decimal_text in replacements.items():
        encoded = encoded.replace(json.dumps(marker), decimal_text)
    if re.search(r"\bNaN\b|\bInfinity\b", encoded):
        raise ValueError("JSON fiscal não aceita NaN ou Infinity.")
    return encoded


def serialize_json_preserving_decimals(payload: Any) -> str:
    """Render editable JSON while keeping Decimal values as JSON numbers."""

    encodings: dict[str, str] = {}

    def collect(value: Any, path: str) -> None:
        if isinstance(value, Decimal):
            encodings[path] = "number"
        elif isinstance(value, dict):
            for key, item in value.items():
                collect(item, f"{path}.{key}" if path else key)
        elif isinstance(value, list):
            for item in value:
                collect(item, f"{path}[]")

    collect(payload, "")
    return serialize_contract_json(payload, encodings)
