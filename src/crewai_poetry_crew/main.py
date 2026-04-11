#!/usr/bin/env python

from __future__ import annotations

import json
import sys
import warnings
from datetime import datetime
from typing import Any

from crewai_poetry_crew.crew import CrewAIPoetryCrew
from crewai_poetry_crew.poem_flow import PoemFlow
from crewai_poetry_crew.utilities.create_logger import create_logger
from crewai_poetry_crew.utilities.poem_event_listener import PoemEventListener
from crewai_poetry_crew.utilities.read_personas import get_persona
from crewai_poetry_crew.utilities.runtime_config import get_runtime_config

logger = create_logger("crewai")
_event_listener = PoemEventListener()  # Registers event handlers on the CrewAI bus.

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")


def build_inputs(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """Build runtime inputs from externalized configuration."""
    config = get_runtime_config()
    persona = get_persona(name=config.persona.id)

    inputs = {
        "REVIEW_LENGTH": config.experiment.review_length,
        "CONCEPTS": str(config.experiment.concepts),
        "CONCEPT_SENTENCES": config.experiment.concept_sentences,
        "SEED_SENTENCES": config.experiment.seed_sentences,
        "ARCHITECT_NOTES": config.experiment.architect_notes,
        "POET_NAME": persona.name,
        "POET_DESCRIPTION": persona.description,
        "POET_AGENT": persona.poet_agent,
        "POET_TASK": persona.poet_task,
        "PSYCHOLOGIST_AGENT": persona.psychologist_agent,
        "PSYCHOLOGIST_TASK": persona.psychologist_task,
        "ARCHITECT_AGENT": persona.architect_agent,
        "ARCHITECT_TASK": persona.architect_task,
        "EDITOR_AGENT": persona.editor_agent,
        "EDITOR_TASK": persona.editor_task,
        "PROMPT": config.experiment.prompt,
        "current_year": str(datetime.now().year),
    }

    if extra:
        inputs.update(extra)
    return inputs


def run() -> dict[str, Any]:
    """Run the configured poetry pipeline via the custom orchestrator."""
    result = PoemFlow().kickoff(inputs=build_inputs())
    logger.info("Pipeline completed. Artifacts: %s", result.get("run_dir"))
    return result


def train() -> None:
    """CrewAI train entrypoint (kept for script compatibility)."""
    CrewAIPoetryCrew().crew().train(
        n_iterations=int(sys.argv[1]),
        filename=sys.argv[2],
        inputs=build_inputs(),
    )


def replay() -> None:
    """CrewAI replay entrypoint (kept for script compatibility)."""
    CrewAIPoetryCrew().crew().replay(task_id=sys.argv[1])


def test() -> None:
    """CrewAI test entrypoint (kept for script compatibility)."""
    CrewAIPoetryCrew().crew().test(
        n_iterations=int(sys.argv[1]),
        eval_llm=sys.argv[2],
        inputs=build_inputs(),
    )


def run_with_trigger() -> dict[str, Any]:
    """Run the pipeline with a trigger payload passed via CLI argument."""
    if len(sys.argv) < 2:
        raise RuntimeError("No trigger payload provided. Supply JSON payload as argument.")

    try:
        trigger_payload = json.loads(sys.argv[1])
    except json.JSONDecodeError as exc:
        raise RuntimeError("Invalid JSON payload provided as argument") from exc

    return PoemFlow().kickoff(
        inputs=build_inputs(extra={
            "crewai_trigger_payload": trigger_payload,
        })
    )
