from crewai import Task, Agent
from typing import Callable, Any, List

from crewai_poetry_crew.utilities.globals import REVIEW_LENGTH
from crewai_poetry_crew.utilities.load_template import load_task_template
from crewai_poetry_crew.utilities.models import CriticModel

def CriticTask(
    task_name: str,
    agent: Agent,
    callback: Callable[[Any], None],
    agent_name: str = None,
    context: List[Task] | None = None,
    verbose: bool = False,
    save_description: bool = False,
) -> Task:
    agent_name = agent_name or "Critic"
    template = load_task_template(agent_name, task_name)
    if save_description:
        from crewai_poetry_crew.utilities.save_to_file import save_to_file
        save_to_file(template["description"], f"descriptions/{task_name}.txt")
    return Task(
        task_name=task_name,
        description=template["description"],
        agent=agent,
        context=context or [],
        output_pydantic=CriticModel,
        callback=callback,
        verbose=verbose,
    )
