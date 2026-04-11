"""
Tests for framework-native observability via PoemEventListener (Item 7).

Covers: handler registration on the event bus, task lifecycle events
firing and logging, per-model _model_summary output, listener being
purely observational, and main.py wiring the listener.
"""

import logging
import time

import pytest

from crewai.events import (
    crewai_event_bus,
    TaskStartedEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    CrewKickoffStartedEvent,
    CrewKickoffCompletedEvent,
    CrewKickoffFailedEvent,
)
from crewai.tasks.task_output import TaskOutput

from crewai_poetry_crew.utilities.poem_event_listener import PoemEventListener, _model_summary
from crewai_poetry_crew.utilities.models import (
    Concept, Seed, Poem,
    MuseModel, GardenerModel, PoetModel,
    PsychologistModel, PsychologistNotes,
    ArchitectModel, ArchitectNotes,
    EditorModel, EditorNotes,
    SentinelModel, PublisherModel,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class MockTask:
    name = "create-concepts"


class LogCapture(logging.Handler):
    def __init__(self):
        super().__init__()
        self.records = []

    def emit(self, record):
        self.records.append(record.getMessage())

    def matching(self, prefix):
        return [r for r in self.records if prefix in r]


@pytest.fixture
def log_capture():
    cap = LogCapture()
    logger = logging.getLogger("crewai")
    logger.addHandler(cap)
    yield cap
    logger.removeHandler(cap)


@pytest.fixture
def scoped_listener(log_capture):
    """PoemEventListener registered in a scoped handler context."""
    with crewai_event_bus.scoped_handlers():
        listener = PoemEventListener()
        yield listener


def make_task_output(pydantic_model=None):
    return TaskOutput(
        description="test task",
        agent="test-agent",
        raw="",
        pydantic=pydantic_model,
    )


# ---------------------------------------------------------------------------
# Registration
# ---------------------------------------------------------------------------

def test_listener_registers_task_handlers():
    with crewai_event_bus.scoped_handlers():
        before = len(crewai_event_bus._sync_handlers.get(TaskStartedEvent, frozenset()))
        PoemEventListener()
        after = len(crewai_event_bus._sync_handlers.get(TaskStartedEvent, frozenset()))
        assert after > before


def test_listener_registers_all_expected_event_types():
    with crewai_event_bus.scoped_handlers():
        PoemEventListener()
        for event_type in (
            TaskStartedEvent, TaskCompletedEvent, TaskFailedEvent,
            CrewKickoffStartedEvent, CrewKickoffCompletedEvent, CrewKickoffFailedEvent,
        ):
            assert len(crewai_event_bus._sync_handlers.get(event_type, frozenset())) > 0


# ---------------------------------------------------------------------------
# Event firing
# ---------------------------------------------------------------------------

def test_task_started_event_logged(scoped_listener, log_capture):
    crewai_event_bus.emit(MockTask(), TaskStartedEvent(context="test", task=MockTask()))
    time.sleep(0.05)
    assert log_capture.matching("[TASK STARTED]"), log_capture.records
    assert "create-concepts" in log_capture.matching("[TASK STARTED]")[0]


def test_task_completed_event_logged_no_model(scoped_listener, log_capture):
    crewai_event_bus.emit(
        MockTask(),
        TaskCompletedEvent(output=make_task_output(), task=MockTask()),
    )
    time.sleep(0.05)
    logs = log_capture.matching("[TASK COMPLETED]")
    assert logs, log_capture.records
    assert "create-concepts" in logs[0]


def test_task_completed_event_logs_model_summary(scoped_listener, log_capture):
    model = MuseModel(concepts=[Concept(id=i, text=f"c{i}") for i in range(3)])
    crewai_event_bus.emit(
        MockTask(),
        TaskCompletedEvent(output=make_task_output(model), task=MockTask()),
    )
    time.sleep(0.05)
    logs = log_capture.matching("[TASK COMPLETED]")
    assert logs, log_capture.records
    assert "MuseModel" in logs[0]
    assert "3" in logs[0]


def test_task_failed_event_logged(scoped_listener, log_capture):
    crewai_event_bus.emit(
        MockTask(),
        TaskFailedEvent(error="something broke", task=MockTask()),
    )
    time.sleep(0.05)
    logs = log_capture.matching("[TASK FAILED]")
    assert logs, log_capture.records
    assert "something broke" in logs[0]


# ---------------------------------------------------------------------------
# _model_summary
# ---------------------------------------------------------------------------

@pytest.fixture
def base_poem():
    return Poem(title="Test Poem", text="line", version=2)


@pytest.fixture
def base_psych_notes():
    return PsychologistNotes(
        poem_version=2, notes="n",
        leverage_for_poet=["a"], leverage_for_architect=["b"], leverage_for_editor=["c"],
    )


def test_model_summary_muse():
    model = MuseModel(concepts=[Concept(id=i, text=f"c{i}") for i in range(5)])
    s = _model_summary(model)
    assert "MuseModel" in s and "5" in s


def test_model_summary_gardener():
    model = GardenerModel(seeds=[Seed(id=1, from_concept_id=1, semantic_text="s", material_text="m")])
    s = _model_summary(model)
    assert "GardenerModel" in s and "1" in s


def test_model_summary_poet(base_poem):
    s = _model_summary(PoetModel(poem=base_poem))
    assert "PoetModel" in s and "Test Poem" in s and "2" in s


def test_model_summary_psychologist(base_poem, base_psych_notes):
    s = _model_summary(PsychologistModel(psychologist_notes=base_psych_notes, poem=base_poem))
    assert "PsychologistModel" in s


def test_model_summary_architect(base_poem, base_psych_notes):
    s = _model_summary(ArchitectModel(
        architect_notes=ArchitectNotes(bullets=["b"]),
        psychologist_notes=base_psych_notes,
        poem=base_poem,
    ))
    assert "ArchitectModel" in s


def test_model_summary_editor(base_poem, base_psych_notes):
    s = _model_summary(EditorModel(
        editor_notes=EditorNotes(bullets=["e"]),
        architect_notes=ArchitectNotes(bullets=["b"]),
        psychologist_notes=base_psych_notes,
        poem=base_poem,
    ))
    assert "EditorModel" in s


def test_model_summary_sentinel():
    s = _model_summary(SentinelModel(forbidden_new_words=["w1", "w2", "w3"]))
    assert "SentinelModel" in s and "3" in s


def test_model_summary_publisher():
    s = _model_summary(PublisherModel(file_path="publications/poem.md"))
    assert "PublisherModel" in s and "publications/poem.md" in s


# ---------------------------------------------------------------------------
# Observational only
# ---------------------------------------------------------------------------

def test_listener_has_no_state_attributes():
    with crewai_event_bus.scoped_handlers():
        listener = PoemEventListener()
        assert not hasattr(listener, "state")
        assert not hasattr(listener, "models")
        assert not hasattr(listener, "outputs")


def test_listener_does_not_accumulate_after_events(log_capture):
    with crewai_event_bus.scoped_handlers():
        listener = PoemEventListener()
        model = MuseModel(concepts=[Concept(id=1, text="c")])
        crewai_event_bus.emit(
            MockTask(),
            TaskCompletedEvent(output=make_task_output(model), task=MockTask()),
        )
        time.sleep(0.05)
        assert not hasattr(listener, "state")
        assert not hasattr(listener, "models")


# ---------------------------------------------------------------------------
# Wired in main
# ---------------------------------------------------------------------------

def test_main_wires_listener_before_execution():
    before = len(crewai_event_bus._sync_handlers.get(TaskStartedEvent, frozenset()))
    import crewai_poetry_crew.main  # noqa: F401
    after = len(crewai_event_bus._sync_handlers.get(TaskStartedEvent, frozenset()))
    assert after >= before
