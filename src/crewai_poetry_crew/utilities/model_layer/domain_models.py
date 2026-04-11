from typing import List, Literal, TypeAlias

from pydantic import BaseModel, Field


class Concept(BaseModel):
    type: Literal["concept"] = Field("concept", description="Model type discriminator.")
    id: int
    text: str = Field(..., description="One emotionally distinct concept universe.")


class Seed(BaseModel):
    type: Literal["seed"] = Field("seed", description="Model type discriminator.")
    id: int
    from_concept_id: int
    semantic_text: str = Field(
        ...,
        description=(
            "Conceptual or emotional nucleus distilled from the concept. "
            "May name pressure, emotional logic, or symbolic force when such "
            "abstraction is appropriate to the downstream poet persona."
        ),
    )
    material_text: str = Field(
        ...,
        description=(
            "Concrete residue distilled from the concept. "
            "Contains only observable objects, actions, repetitions, or "
            "behavioral details, without abstraction or emotional naming."
        ),
    )


class Poem(BaseModel):
    type: Literal["poem"] = Field("poem", description="Model type discriminator.")
    title: str = Field(..., description="Single-line title of the poem.")
    text: str = Field(..., description="Raw multi-line poem text with indentation preserved.")
    version: int = Field(0, description="Integer version number of the poem.")


class ArchitectNotes(BaseModel):
    type: Literal["architect_notes"] = Field(
        "architect_notes", description="Model type discriminator."
    )
    bullets: List[str] = Field(..., description="Summary bullets of architectural changes.")


class EditorNotes(BaseModel):
    type: Literal["editor_notes"] = Field("editor_notes", description="Model type discriminator.")
    bullets: List[str] = Field(..., description="Summary bullets of editorial suggestions.")


class Review(BaseModel):
    type: Literal["review"] = Field("review", description="Model type discriminator.")
    title: str
    body: str = Field(..., description="Full critic review text.")


class TraumaLoop(BaseModel):
    label: str
    description: str
    evidence_lines: List[str]


class AttachmentDynamics(BaseModel):
    style: str = Field(..., description="e.g., avoidant, ambivalent, disorganized, secure")
    description: str
    evidence_lines: List[str]


class Dissociation(BaseModel):
    present: bool
    description: str
    evidence_lines: List[str]


class TimeDynamics(BaseModel):
    patterns: List[str]
    description: str
    evidence_lines: List[str]


class ContainmentStrategy(BaseModel):
    strategies: List[str]
    description: str
    evidence_lines: List[str]


class DefenseMechanism(BaseModel):
    label: str
    description: str
    evidence_lines: List[str]


class PsychologistNotes(BaseModel):
    type: Literal["psychologist_notes"] = Field(
        "psychologist_notes", description="Model type discriminator."
    )
    poem_version: int
    notes: str
    leverage_for_poet: List[str]
    leverage_for_architect: List[str]
    leverage_for_editor: List[str]


Concepts: TypeAlias = List[Concept]
Seeds: TypeAlias = List[Seed]
