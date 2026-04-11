"""
Tests for validation guardrails (Item 4).

Covers: guardrail instantiation for all model types, valid model
acceptance, invalid model rejection, and crew initialisation.
"""

import pytest

from crewai_poetry_crew.utilities.validation_guardrails import (
    create_validation_guardrail_for_model,
)
from crewai_poetry_crew.utilities.models import (
    MuseModel, GardenerModel, PoetModel, PsychologistModel,
    ArchitectModel, EditorModel, SentinelModel, EvaluatorModel,
    CriticModel, PublisherModel, Concept,
)


ALL_MODEL_TYPES = [
    (MuseModel.__name__, MuseModel),
    (GardenerModel.__name__, GardenerModel),
    (PoetModel.__name__, PoetModel),
    (PsychologistModel.__name__, PsychologistModel),
    (ArchitectModel.__name__, ArchitectModel),
    (EditorModel.__name__, EditorModel),
    (SentinelModel.__name__, SentinelModel),
    (EvaluatorModel.__name__, EvaluatorModel),
    (CriticModel.__name__, CriticModel),
    (PublisherModel.__name__, PublisherModel),
]


class MockTaskOutput:
    def __init__(self, model):
        self.pydantic = model
        self.raw = str(model)


@pytest.mark.parametrize("name,model_class", ALL_MODEL_TYPES)
def test_guardrail_instantiation(name, model_class):
    guardrail = create_validation_guardrail_for_model(model_class, max_retries=3)
    assert guardrail is not None


def test_all_guardrails_created():
    guardrails = {
        name: create_validation_guardrail_for_model(model_class, max_retries=3)
        for name, model_class in ALL_MODEL_TYPES
    }
    assert len(guardrails) == 10


def test_valid_model_passes_validation():
    guardrail = create_validation_guardrail_for_model(MuseModel, max_retries=3)
    model = MuseModel(concepts=[Concept(id=1, text="c1"), Concept(id=2, text="c2")])
    output = MockTaskOutput(model)

    validated = guardrail.validate(output)

    assert validated is not None
    assert isinstance(validated, MuseModel)
    assert len(validated.concepts) == 2


def test_invalid_model_raises_on_max_retries():
    guardrail = create_validation_guardrail_for_model(MuseModel, max_retries=1)

    class WrongModel:
        pass

    output = MockTaskOutput(WrongModel())

    with pytest.raises(RuntimeError):
        guardrail.validate(output)


def test_crew_has_guardrails_attribute():
    from crewai_poetry_crew.crew import CrewAIPoetryCrew

    crew = CrewAIPoetryCrew()
    assert hasattr(crew, "guardrails")
    assert isinstance(crew.guardrails, dict)


def test_guardrails_populated_after_init(tmp_path, monkeypatch):
    from crewai_poetry_crew.crew import CrewAIPoetryCrew

    monkeypatch.chdir(tmp_path)
    crew = CrewAIPoetryCrew()
    crew.init_logging_and_state({"PROMPT": "test"})

    assert len(crew.guardrails) == 10
    for name, _ in ALL_MODEL_TYPES:
        assert name in crew.guardrails
