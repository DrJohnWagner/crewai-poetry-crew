#!/usr/bin/env python
import os
import sys
import json
import warnings
from pathlib import Path
from datetime import datetime

from crewai_poetry_crew.crew import CrewAIPoetryCrew
from crewai_poetry_crew.poem_flow import PoemFlow
from .redirect import redirect_stdout, redirect_stderr
from crewai_poetry_crew.utilities.read_personas import get_persona
from crewai_poetry_crew.utilities.globals import GLOBAL_INPUTS
from crewai_poetry_crew.utilities.create_logger import create_logger
from crewai_poetry_crew.utilities.create_logger import create_log_file
from crewai_poetry_crew.utilities.poem_event_listener import PoemEventListener

logger = create_logger("crewai")
_event_listener = PoemEventListener()  # registers handlers on the CrewAI event bus

PROMPT = "Your name is a knot I can't untie in my chest."

persona = get_persona(name="Richard-Siken")

warnings.filterwarnings("ignore", category=SyntaxWarning, module="pysbd")

# ---------------------------------------------------------------------------
# Base INPUTS
# ---------------------------------------------------------------------------

INPUTS = {
    "REVIEW_LENGTH": "300-500",
    "CONCEPTS": "5",
    "CONCEPT_SENTENCES": "4-6",
    "SEED_SENTENCES": "3-5",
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
    "PROMPT": PROMPT,
}

# Merge in the agent model JSON examples
INPUTS |= GLOBAL_INPUTS

# Configuration flag: Use Flow-based orchestration (True) or Crew-based (False)
USE_FLOW = os.getenv("USE_FLOW", "false").lower() in ("true", "1", "yes")

def run():
    """
    Run the poetry pipeline.
    
    Uses Flow-based orchestration by default, with option to fall back to Crew.
    Set USE_FLOW environment variable to control orchestration method.
    """
    inputs = INPUTS | {
        "topic": "AI LLMs",
        "current_year": str(datetime.now().year),
    }

    try:
        filename = create_log_file(name="crewai", suffix=".out")
        with open(filename, "w") as f:
            with redirect_stdout(f), redirect_stderr(f):
                if USE_FLOW:
                    logger.info("[MAIN] Using Flow-based orchestration")
                    result = PoemFlow().kickoff(inputs=inputs)
                    logger.info(f"Flow execution completed: {result}")
                    print(f"\nFlow Output:\n{result}\n", file=sys.stderr)
                else:
                    logger.info("[MAIN] Using Crew-based orchestration")
                    result = CrewAIPoetryCrew().crew().kickoff(inputs=inputs)
                    logger.info(f"Crew execution completed: {result}")
                    print(f"\nCrew Output:\n{result.raw}\n", file=sys.stderr)
                    print(f"\nToken Usage:\n{result.token_usage}\n", file=sys.stderr)
    except Exception as e:
        logger.error(f"Execution failed: {e}")
        raise Exception(f"An error occurred while running the pipeline: {e}")

def train():
    """
    Train the crew for a given number of iterations.
    
    Note: Training is only supported with Crew-based orchestration.
    """
    if USE_FLOW:
        logger.warning("[MAIN] Training is not yet supported with Flow orchestration. Using Crew instead.")
    
    inputs = INPUTS | {
        "topic": "AI LLMs",
        "current_year": str(datetime.now().year),
    }
    try:
        CrewAIPoetryCrew().crew().train(
            n_iterations=int(sys.argv[1]),
            filename=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise Exception(f"An error occurred while training the crew: {e}")


def replay():
    """
    Replay the crew execution from a specific task.
    
    Note: Replay is only supported with Crew-based orchestration.
    """
    if USE_FLOW:
        raise NotImplementedError("Replay is not yet supported with Flow orchestration.")
    
    try:
        CrewAIPoetryCrew().crew().replay(task_id=sys.argv[1])
    except Exception as e:
        raise Exception(f"An error occurred while replaying the crew: {e}")


def test():
    """
    Test the crew execution and returns the results.
    """
    inputs = INPUTS | {
        "topic": "AI LLMs",
        "current_year": str(datetime.now().year),
    }

    try:
        CrewAIPoetryCrew().crew().test(
            n_iterations=int(sys.argv[1]),
            eval_llm=sys.argv[2],
            inputs=inputs,
        )
    except Exception as e:
        raise Exception(f"An error occurred while testing the crew: {e}")


def run_with_trigger():
    """
    Run the crew with trigger payload.
    """
    import json as _json

    if len(sys.argv) < 2:
        raise Exception("No trigger payload provided. Please provide JSON payload as argument.")

    try:
        trigger_payload = _json.loads(sys.argv[1])
    except _json.JSONDecodeError:
        raise Exception("Invalid JSON payload provided as argument")

    inputs = INPUTS | {
        "crewai_trigger_payload": trigger_payload,
        "topic": "",
        "current_year": "",
    }

    try:
        result = CrewAIPoetryCrew().crew().kickoff(inputs=inputs)
        return result
    except Exception as e:
        raise Exception(f"An error occurred while running the crew with trigger: {e}")
