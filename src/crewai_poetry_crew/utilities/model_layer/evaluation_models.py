from typing import Literal

from pydantic import BaseModel, Field


class EvaluatorModel(BaseModel):
    """Neutral evaluation of two poem versions for a given persona-poet."""

    type: Literal["evaluator_model"] = Field(
        "evaluator_model",
        description="Discriminator for the evaluator model type.",
    )
    persona: str = Field(
        ...,
        description=(
            "Name of the persona-poet whose identity is used for evaluation "
            "(e.g. 'Richard Siken')."
        ),
    )
    version_a: int = Field(..., description="Version number of poem_a (lower version).")
    version_b: int = Field(..., description="Version number of poem_b (higher version).")

    persona_alignment_a: float = Field(..., ge=0.0, le=1.0)
    persona_alignment_b: float = Field(..., ge=0.0, le=1.0)
    persona_alignment_difference: float = Field(...)

    global_escalation_a: float = Field(..., ge=0.0, le=1.0)
    global_escalation_b: float = Field(..., ge=0.0, le=1.0)

    pressure_instability_a: float = Field(..., ge=0.0, le=1.0)
    pressure_instability_b: float = Field(..., ge=0.0, le=1.0)

    motif_evolution_a: float = Field(..., ge=0.0, le=1.0)
    motif_evolution_b: float = Field(..., ge=0.0, le=1.0)

    reader_score_a: int = Field(..., ge=0, le=100)
    reader_score_b: int = Field(..., ge=0, le=100)
    persona_score_a: int = Field(..., ge=0, le=100)
    persona_score_b: int = Field(..., ge=0, le=100)

    summary: str = Field(...)
    risks_or_regressions: str = Field(...)
