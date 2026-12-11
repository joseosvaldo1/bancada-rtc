"""Comparison projection limited to explicitly mapped result fields."""

from __future__ import annotations

import json
import re
from decimal import Decimal
from typing import Any
from uuid import UUID

from bancada_rtc.application.ports import HistoryRepository
from bancada_rtc.domain.errors import FieldIssue, InputValidationError
from bancada_rtc.domain.models import Comparison


def _lookup(value: dict[str, Any], path: str) -> tuple[bool, Any]:
    current: Any = value
    for key in path.split("."):
        if isinstance(current, dict) and key in current:
            current = current[key]
        elif isinstance(current, list) and key.isdecimal() and int(key) < len(current):
            current = current[int(key)]
        else:
            return False, None
    return True, current


def _canonical_path(path: str) -> str:
    return re.sub(r"\.(\d+)(?=\.|$)", "[]", path)


def _equivalent(left: Any, right: Any) -> bool:
    def numeric(value: Any) -> Decimal | None:
        if isinstance(value, bool):
            return None
        if isinstance(value, Decimal):
            return value
        if isinstance(value, int):
            return Decimal(value)
        if isinstance(value, str) and re.fullmatch(r"-?(?:0|[1-9]\d*)(?:\.\d+)?", value):
            return Decimal(value)
        return None

    left_number = numeric(left)
    right_number = numeric(right)
    if left_number is not None and right_number is not None:
        return left_number == right_number
    return left == right


def _leaf_paths(value: Any, prefix: str = "") -> set[str]:
    if isinstance(value, dict):
        return {
            path
            for key, child in value.items()
            for path in _leaf_paths(child, f"{prefix}.{key}" if prefix else key)
        }
    if isinstance(value, list):
        return {path for child in value for path in _leaf_paths(child, f"{prefix}[]")}
    return {prefix} if prefix else set()


class ComparisonService:
    def __init__(self, repository: HistoryRepository) -> None:
        self._repository = repository

    def compare(
        self,
        left_id: UUID,
        right_id: UUID,
        input_field_mapping: dict[str, tuple[str, str]],
        result_field_mapping: dict[str, tuple[str, str]],
    ) -> Comparison:
        left = self._repository.get_simulation(left_id)
        right = self._repository.get_simulation(right_id)
        if left is None or right is None:
            raise InputValidationError(
                [FieldIssue("simulations", "Selecione duas simulações concluídas do histórico.")]
            )
        left_scenario = self._repository.get_scenario(left.scenario_id)
        right_scenario = self._repository.get_scenario(right.scenario_id)
        if left_scenario is None or right_scenario is None:
            raise LookupError("Os cenários associados às simulações não foram encontrados.")

        input_differences: dict[str, tuple[Any, Any]] = {}
        unavailable: list[str] = []
        for semantic_name, (left_path, right_path) in input_field_mapping.items():
            left_found, left_value = _lookup(left_scenario.input_data, left_path)
            right_found, right_value = _lookup(right_scenario.input_data, right_path)
            if not left_found or not right_found:
                unavailable.append(f"entrada.{semantic_name}")
                continue
            if not _equivalent(left_value, right_value):
                input_differences[semantic_name] = (left_value, right_value)
        mapped_left_inputs = {_canonical_path(paths[0]) for paths in input_field_mapping.values()}
        mapped_right_inputs = {_canonical_path(paths[1]) for paths in input_field_mapping.values()}
        for path in sorted(_leaf_paths(left_scenario.input_data) - mapped_left_inputs):
            unavailable.append(f"entrada.esquerda.{path}")
        for path in sorted(_leaf_paths(right_scenario.input_data) - mapped_right_inputs):
            unavailable.append(f"entrada.direita.{path}")

        left_result = json.loads(left.response_payload, parse_float=Decimal)
        right_result = json.loads(right.response_payload, parse_float=Decimal)
        result_differences: dict[str, tuple[Any, Any]] = {}
        for semantic_name, (left_path, right_path) in result_field_mapping.items():
            left_found, left_value = _lookup(left_result, left_path)
            right_found, right_value = _lookup(right_result, right_path)
            if not left_found or not right_found:
                unavailable.append(f"resultado.{semantic_name}")
            elif not _equivalent(left_value, right_value):
                result_differences[semantic_name] = (left_value, right_value)
        mapped_left_results = {_canonical_path(paths[0]) for paths in result_field_mapping.values()}
        mapped_right_results = {
            _canonical_path(paths[1]) for paths in result_field_mapping.values()
        }
        for path in sorted(_leaf_paths(left_result) - mapped_left_results):
            unavailable.append(f"resultado.esquerda.{path}")
        for path in sorted(_leaf_paths(right_result) - mapped_right_results):
            unavailable.append(f"resultado.direita.{path}")

        return Comparison(
            left_simulation_id=left.id,
            right_simulation_id=right.id,
            input_differences=input_differences,
            result_differences=result_differences,
            unavailable_fields=tuple(unavailable),
        )
