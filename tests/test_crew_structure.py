"""
Tests for crew structure and flow orchestration (Item 5).

Covers: task method accessibility on the crew, execution order
traceability, flow instantiation, and state initialisation.
"""

import pytest

from crewai_poetry_crew.crew import CrewAIPoetryCrew
from crewai_poetry_crew.poem_flow import PoemFlow, PoemFlowOrchestrator
from crewai_poetry_crew.flow_state import PoemFlowState


REQUIRED_TASK_METHODS = [
    "create_concepts", "sow_seeds", "write_poem",
    "psychoanalyse_poem_not", "architect_poem_not", "edit_poem_not",
    "screen_poem_not", "revise_poem_not",
    "psychoanalyse_poem_one", "architect_poem_one", "edit_poem_one",
    "screen_poem_one", "revise_poem_one",
    "psychoanalyse_poem_two", "architect_poem_two", "edit_poem_two",
    "screen_poem_two", "revise_poem_two",
    "psychoanalyse_poem_three", "architect_poem_three", "edit_poem_three",
    "screen_poem_three", "finalise_poem",
]

OPTIONAL_TASK_METHODS = [
    "evaluate_poem_not", "evaluate_poem_one", "evaluate_poem_two",
    "evaluate_poem_three", "evaluate_poem",
    "review_poem", "publish_poem",
]


@pytest.fixture
def crew():
    return CrewAIPoetryCrew()


@pytest.fixture
def flow():
    return PoemFlowOrchestrator()


@pytest.mark.parametrize("method_name", REQUIRED_TASK_METHODS)
def test_required_task_methods_exist(crew, method_name):
    assert hasattr(crew, method_name)
    assert callable(getattr(crew, method_name))


@pytest.mark.parametrize("method_name", OPTIONAL_TASK_METHODS)
def test_optional_task_methods_callable_if_present(crew, method_name):
    if hasattr(crew, method_name):
        assert callable(getattr(crew, method_name))


def test_flow_instantiation(flow):
    assert flow is not None
    assert hasattr(flow, "crew")
    assert hasattr(flow, "state")
    assert hasattr(flow, "kickoff")


def test_poem_flow_alias():
    flow = PoemFlow()
    assert isinstance(flow, PoemFlowOrchestrator)


def test_flow_has_poem_flow_state(flow):
    assert isinstance(flow.state, PoemFlowState)
    assert flow.state.execution_stage == "initialized"


def test_flow_initial_history_empty(flow):
    assert flow._execution_state == {}
    assert flow._task_history == []


@pytest.mark.parametrize("task_name,expected_iteration", [
    ("psychoanalyse_poem_not", "not"),
    ("edit_poem_one", "one"),
    ("revise_poem_two", "two"),
    ("architect_poem_three", "three"),
    ("write_poem", "initial"),
    ("finalise_poem", "initial"),
])
def test_extract_iteration(flow, task_name, expected_iteration):
    assert flow._extract_iteration(task_name) == expected_iteration
