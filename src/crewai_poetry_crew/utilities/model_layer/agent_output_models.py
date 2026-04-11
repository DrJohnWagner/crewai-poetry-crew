from typing import Literal

from pydantic import BaseModel, Field

from crewai_poetry_crew.utilities.model_layer.domain_models import (
    ArchitectNotes,
    Concepts,
    Poem,
    PsychologistNotes,
    Review,
    Seeds,
    EditorNotes,
)
from crewai_poetry_crew.utilities.model_layer.evaluation_models import EvaluatorModel


class MuseModel(BaseModel):
    type: Literal["muse_model"] = Field("muse_model", description="Model type discriminator.")
    concepts: Concepts


class GardenerModel(BaseModel):
    type: Literal["gardener_model"] = Field(
        "gardener_model", description="Model type discriminator."
    )
    seeds: Seeds


class PoetModel(BaseModel):
    type: Literal["poet_model"] = Field("poet_model", description="Model type discriminator.")
    poem: Poem


class PsychologistModel(BaseModel):
    type: Literal["psychologist_model"] = Field(
        "psychologist_model", description="Model type discriminator."
    )
    psychologist_notes: PsychologistNotes
    poem: Poem


class ArchitectModel(BaseModel):
    type: Literal["architect_model"] = Field(
        "architect_model", description="Model type discriminator."
    )
    architect_notes: ArchitectNotes
    psychologist_notes: PsychologistNotes
    poem: Poem


class EditorModel(BaseModel):
    type: Literal["editor_model"] = Field("editor_model", description="Model type discriminator.")
    editor_notes: EditorNotes
    architect_notes: ArchitectNotes
    psychologist_notes: PsychologistNotes
    poem: Poem


class SentinelModel(BaseModel):
    type: Literal["sentinel_model"] = Field(
        "sentinel_model", description="Model type discriminator."
    )
    forbidden_new_words: list[str]


class CriticModel(BaseModel):
    type: Literal["critic_model"] = Field("critic_model", description="Model type discriminator.")
    review: Review


class PublisherModel(BaseModel):
    type: Literal["publisher_model"] = Field(
        "publisher_model", description="Model type discriminator."
    )
    file_path: str


__all__ = [
    "MuseModel",
    "GardenerModel",
    "PoetModel",
    "PsychologistModel",
    "ArchitectModel",
    "EditorModel",
    "SentinelModel",
    "EvaluatorModel",
    "CriticModel",
    "PublisherModel",
]
