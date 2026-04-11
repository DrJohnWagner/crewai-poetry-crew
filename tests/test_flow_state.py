"""
Tests for PoemFlowState typed state (Item 6).

Covers: initial state, complete model storage for all agent types,
iteration history tracking, latest accessors, and state summary.
"""

import pytest

from crewai_poetry_crew.flow_state import PoemFlowState
from crewai_poetry_crew.utilities.models import (
    Concept, Seed, Poem,
    MuseModel, GardenerModel, PoetModel,
    PsychologistModel, PsychologistNotes,
    ArchitectModel, ArchitectNotes,
    EditorModel, EditorNotes,
    SentinelModel,
)


@pytest.fixture
def state():
    return PoemFlowState()


@pytest.fixture
def poem():
    return Poem(title="Test Poem", text="line one\nline two", version=1)


@pytest.fixture
def psych_notes():
    return PsychologistNotes(
        poem_version=1,
        notes="analysis",
        leverage_for_poet=["p"],
        leverage_for_architect=["a"],
        leverage_for_editor=["e"],
    )


# ---------------------------------------------------------------------------
# Initial state
# ---------------------------------------------------------------------------

def test_initial_state_all_none_or_empty(state):
    assert state.muse_output is None
    assert state.gardener_output is None
    assert state.current_poem is None
    assert state.critic_output is None
    assert state.publisher_output is None
    assert len(state.poet_outputs) == 0
    assert len(state.psychologist_outputs) == 0
    assert len(state.architect_outputs) == 0
    assert len(state.editor_outputs) == 0
    assert len(state.sentinel_outputs) == 0
    assert len(state.evaluator_outputs) == 0
    assert len(state.completed_tasks) == 0
    assert state.execution_stage == "initialized"


# ---------------------------------------------------------------------------
# Model storage
# ---------------------------------------------------------------------------

def test_muse_model_stored(state):
    model = MuseModel(concepts=[Concept(id=1, text="c1"), Concept(id=2, text="c2")])
    state.update_from_muse(model)

    assert isinstance(state.muse_output, MuseModel)
    assert len(state.muse_output.concepts) == 2
    assert "create_concepts" in state.completed_tasks


def test_gardener_model_stored(state):
    model = GardenerModel(seeds=[
        Seed(id=1, from_concept_id=1, semantic_text="s1", material_text="m1"),
        Seed(id=2, from_concept_id=1, semantic_text="s2", material_text="m2"),
    ])
    state.update_from_gardener(model)

    assert isinstance(state.gardener_output, GardenerModel)
    assert len(state.gardener_output.seeds) == 2


def test_poet_model_stored_and_current_poem_updated(state, poem):
    model = PoetModel(poem=poem)
    state.update_from_poet(model, iteration="initial")

    assert isinstance(state.poet_outputs["initial"], PoetModel)
    assert state.current_poem == poem


def test_psychologist_model_stored(state, poem, psych_notes):
    model = PsychologistModel(psychologist_notes=psych_notes, poem=poem)
    state.update_from_psychologist(model, iteration="not")

    assert isinstance(state.psychologist_outputs["not"], PsychologistModel)
    assert state.latest_psychologist_notes == psych_notes


def test_architect_model_stored(state, poem, psych_notes):
    arch_notes = ArchitectNotes(bullets=["structure", "rhythm"])
    model = ArchitectModel(
        architect_notes=arch_notes,
        psychologist_notes=psych_notes,
        poem=poem,
    )
    state.update_from_architect(model, iteration="not")

    assert isinstance(state.architect_outputs["not"], ArchitectModel)
    assert state.latest_architect_notes == arch_notes


def test_editor_model_stored(state, poem, psych_notes):
    arch_notes = ArchitectNotes(bullets=["b"])
    editor_notes = EditorNotes(bullets=["clarity", "punctuation"])
    model = EditorModel(
        editor_notes=editor_notes,
        architect_notes=arch_notes,
        psychologist_notes=psych_notes,
        poem=poem,
    )
    state.update_from_editor(model, iteration="not")

    assert isinstance(state.editor_outputs["not"], EditorModel)
    assert state.latest_editor_notes == editor_notes


def test_sentinel_model_stored(state):
    model = SentinelModel(forbidden_new_words=["word1", "word2"])
    state.update_from_sentinel(model, iteration="not")

    assert isinstance(state.sentinel_outputs["not"], SentinelModel)
    assert len(state.sentinel_outputs["not"].forbidden_new_words) == 2


# ---------------------------------------------------------------------------
# Iteration history
# ---------------------------------------------------------------------------

def test_multiple_iterations_all_stored(state):
    for i, iteration in enumerate(["not", "one", "two"]):
        notes = PsychologistNotes(
            poem_version=i,
            notes=f"analysis-{iteration}",
            leverage_for_poet=["p"],
            leverage_for_architect=["a"],
            leverage_for_editor=["e"],
        )
        poem = Poem(title=f"v{i}", text="text", version=i)
        state.update_from_psychologist(
            PsychologistModel(psychologist_notes=notes, poem=poem),
            iteration=iteration,
        )

    assert len(state.psychologist_outputs) == 3
    assert state.psychologist_outputs["not"].psychologist_notes.notes == "analysis-not"
    assert state.psychologist_outputs["one"].psychologist_notes.notes == "analysis-one"


def test_latest_accessor_points_to_most_recent(state):
    for i, iteration in enumerate(["not", "one", "two"]):
        notes = PsychologistNotes(
            poem_version=i,
            notes=f"notes-{iteration}",
            leverage_for_poet=["p"],
            leverage_for_architect=["a"],
            leverage_for_editor=["e"],
        )
        poem = Poem(title=f"v{i}", text="t", version=i)
        state.update_from_psychologist(
            PsychologistModel(psychologist_notes=notes, poem=poem),
            iteration=iteration,
        )

    assert state.latest_psychologist_notes.notes == "notes-two"


# ---------------------------------------------------------------------------
# Summary
# ---------------------------------------------------------------------------

def test_summary_reflects_state(state):
    state.update_from_muse(MuseModel(concepts=[Concept(id=1, text="c")]))
    state.update_from_gardener(GardenerModel(seeds=[
        Seed(id=1, from_concept_id=1, semantic_text="s", material_text="m")
    ]))
    state.update_from_poet(PoetModel(poem=Poem(title="P", text="t", version=0)), "initial")

    summary = state.summary()

    assert summary["has_muse_output"] is True
    assert summary["has_gardener_output"] is True
    assert "initial" in summary["poet_stages"]
    assert summary["completed_tasks_count"] >= 3
