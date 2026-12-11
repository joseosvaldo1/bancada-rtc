"""Domain and application errors exposed to presentation controllers."""

from __future__ import annotations

from dataclasses import dataclass

from bancada_rtc.domain.value_objects import AttemptState


@dataclass(frozen=True, slots=True)
class FieldIssue:
    field: str
    message: str


class InputValidationError(ValueError):
    def __init__(self, issues: list[FieldIssue]) -> None:
        self.issues = tuple(issues)
        super().__init__("Revise os campos inválidos antes de simular.")


class FiscalRejectionError(RuntimeError):
    def __init__(self, message: str, state: AttemptState = AttemptState.ENGINE_REJECTED):
        self.state = state
        super().__init__(message)


class EngineCallError(RuntimeError):
    def __init__(self, message: str, state: AttemptState) -> None:
        self.state = state
        super().__init__(message)
