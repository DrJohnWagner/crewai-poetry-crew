"""
CrewAI-native event listener for the poetry pipeline.

Captures task execution, outputs, and errors via the CrewAI event bus,
providing framework-native observability separate from PoemFlowState.

PoemFlowState is the authoritative source of truth for pipeline data.
This listener is purely observational — it logs what happens without
modifying state.
"""

import logging

from crewai.events import (
    BaseEventListener,
    crewai_event_bus,
    CrewKickoffCompletedEvent,
    CrewKickoffFailedEvent,
    CrewKickoffStartedEvent,
    TaskCompletedEvent,
    TaskFailedEvent,
    TaskStartedEvent,
)

from crewai_poetry_crew.utilities.models import (
    ArchitectModel,
    CriticModel,
    EditorModel,
    EvaluatorModel,
    GardenerModel,
    MuseModel,
    PoetModel,
    PublisherModel,
    PsychologistModel,
    SentinelModel,
)

logger = logging.getLogger("crewai")


class PoemEventListener(BaseEventListener):
    """
    Event listener for the poetry pipeline.

    Registers handlers on the CrewAI event bus to capture task and crew
    lifecycle events. All logging lives here; poem_flow.py and crew.py
    handle state and persistence respectively.
    """

    def setup_listeners(self, crewai_event_bus) -> None:

        @crewai_event_bus.on(TaskStartedEvent)
        def on_task_started(source, event: TaskStartedEvent) -> None:
            task_name = _task_name(event.task)
            logger.info(f"[TASK STARTED] {task_name}")

        @crewai_event_bus.on(TaskCompletedEvent)
        def on_task_completed(source, event: TaskCompletedEvent) -> None:
            task_name = _task_name(event.task)
            model = getattr(event.output, "pydantic", None)
            if model is None:
                logger.info(f"[TASK COMPLETED] {task_name} (no pydantic model)")
                return
            logger.info(f"[TASK COMPLETED] {task_name} → {_model_summary(model)}")

        @crewai_event_bus.on(TaskFailedEvent)
        def on_task_failed(source, event: TaskFailedEvent) -> None:
            task_name = _task_name(event.task)
            logger.error(f"[TASK FAILED] {task_name}: {event.error}")

        @crewai_event_bus.on(CrewKickoffStartedEvent)
        def on_crew_kickoff_started(source, event: CrewKickoffStartedEvent) -> None:
            logger.info(f"[CREW STARTED] {event.crew_name}")

        @crewai_event_bus.on(CrewKickoffCompletedEvent)
        def on_crew_kickoff_completed(source, event: CrewKickoffCompletedEvent) -> None:
            logger.info(f"[CREW COMPLETED] {event.crew_name} (tokens: {event.total_tokens})")

        @crewai_event_bus.on(CrewKickoffFailedEvent)
        def on_crew_kickoff_failed(source, event: CrewKickoffFailedEvent) -> None:
            logger.error(f"[CREW FAILED] {event.crew_name}: {event.error}")


def _task_name(task) -> str:
    """Extract a readable task name from a task object or None."""
    if task is None:
        return "unknown"
    return getattr(task, "name", "unknown")


def _model_summary(model) -> str:
    """Return a concise one-line summary for a pipeline model."""
    if isinstance(model, MuseModel):
        return f"MuseModel ({len(model.concepts)} concepts)"
    if isinstance(model, GardenerModel):
        return f"GardenerModel ({len(model.seeds)} seeds)"
    if isinstance(model, PoetModel):
        return f"PoetModel v{model.poem.version}: {model.poem.title}"
    if isinstance(model, PsychologistModel):
        return "PsychologistModel"
    if isinstance(model, ArchitectModel):
        return "ArchitectModel"
    if isinstance(model, EditorModel):
        return "EditorModel"
    if isinstance(model, SentinelModel):
        return f"SentinelModel ({len(model.forbidden_new_words)} forbidden words)"
    if isinstance(model, EvaluatorModel):
        return f"EvaluatorModel (v{model.version_a} vs v{model.version_b})"
    if isinstance(model, CriticModel):
        return "CriticModel"
    if isinstance(model, PublisherModel):
        return f"PublisherModel → {model.file_path}"
    return type(model).__name__
