"""Validation guardrails for CrewAI structured outputs.

Guardrails validate a single task attempt. Regeneration retries are owned by
orchestration, so invalid payloads never enter state or downstream tasks.
"""

from __future__ import annotations

import logging
from typing import Any, Type

from pydantic import BaseModel, ValidationError

logger = logging.getLogger("crewai")


class ValidationGuardrail:
    """Validate one task output against one Pydantic model contract."""

    def __init__(self, model_class: Type[BaseModel], model_name: str):
        self.model_class = model_class
        self.model_name = model_name

    def validate(self, output: Any) -> BaseModel:
        """Validate output and return a strongly-typed model or raise."""
        model = getattr(output, "pydantic", None)
        if model is None:
            raw = getattr(output, "raw", "")[:200]
            raise RuntimeError(
                f"{self.model_name}: output missing pydantic model. raw[:200]={raw}"
            )

        if not isinstance(model, self.model_class):
            raise RuntimeError(
                f"{self.model_name}: expected {self.model_class.__name__}, "
                f"got {type(model).__name__}"
            )

        try:
            # Re-validate using the authoritative model schema.
            self.model_class.model_validate(model.model_dump())
        except ValidationError as exc:
            raise RuntimeError(
                f"{self.model_name}: schema validation failed: {str(exc)[:500]}"
            ) from exc

        logger.info(f"[VALIDATION OK] {self.model_name}")
        return model


def create_validation_guardrail_for_model(
    model_class: Type[BaseModel],
    max_retries: int = 3,
) -> ValidationGuardrail:
    """Create a guardrail. max_retries is ignored (kept for compatibility)."""
    _ = max_retries
    return ValidationGuardrail(
        model_class=model_class,
        model_name=model_class.__name__,
    )


def validate_and_log_output(
    output: Any,
    guardrail: ValidationGuardrail,
) -> BaseModel:
    """Validate a task output using the provided guardrail."""
    return guardrail.validate(output)
