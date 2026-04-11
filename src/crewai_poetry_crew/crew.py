import logging
import os
from typing import Any, List

from dotenv import load_dotenv
from pydantic import BaseModel

from crewai import Agent, Crew, Process, Task, LLM
from crewai.project import before_kickoff
from crewai.project import CrewBase, agent, crew, task
from crewai.agents.agent_builder.base_agent import BaseAgent

from crewai_poetry_crew.agents.ArchitectAgent import ArchitectAgent
from crewai_poetry_crew.agents.CriticAgent import CriticAgent
from crewai_poetry_crew.agents.EditorAgent import EditorAgent
from crewai_poetry_crew.agents.EvaluatorAgent import EvaluatorAgent
from crewai_poetry_crew.agents.GardenerAgent import GardenerAgent
from crewai_poetry_crew.agents.MuseAgent import MuseAgent
from crewai_poetry_crew.agents.PoetAgent import PoetAgent
from crewai_poetry_crew.agents.PublisherAgent import PublisherAgent
from crewai_poetry_crew.agents.PsychologistAgent import PsychologistAgent
from crewai_poetry_crew.agents.SentinelAgent import SentinelAgent
from crewai_poetry_crew.tasks.ArchitectTask import ArchitectTask
from crewai_poetry_crew.tasks.CriticTask import CriticTask
from crewai_poetry_crew.tasks.EditorTask import EditorTask
from crewai_poetry_crew.tasks.EvaluatorTask import EvaluatorTask
from crewai_poetry_crew.tasks.GardenerTask import GardenerTask
from crewai_poetry_crew.tasks.MuseTask import MuseTask
from crewai_poetry_crew.tasks.PoetTask import PoetTask
from crewai_poetry_crew.tasks.PublisherTask import PublisherTask
from crewai_poetry_crew.tasks.PsychologistTask import PsychologistTask
from crewai_poetry_crew.tasks.SentinelTask import SentinelTask
from crewai_poetry_crew.tools.PrintPoemAndReviewTool import PrintPoemAndReviewTool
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
from crewai_poetry_crew.utilities.runtime_config import get_runtime_config
from crewai_poetry_crew.utilities.validation_guardrails import (
    ValidationGuardrail,
    create_validation_guardrail_for_model,
)

logger = logging.getLogger("crewai")
load_dotenv()

_CONFIG = get_runtime_config()
EVALUATE = _CONFIG.run.evaluate
INCLUDE_CRITIC_AND_PUBLISHER = _CONFIG.run.include_critic_and_publisher

llm = LLM(
    model=_CONFIG.models.primary,
    verbose=_CONFIG.models.verbose,
    temperature=_CONFIG.models.temperature,
    google_api_key=os.getenv("GOOGLE_API_KEY"),
)


@CrewBase
class CrewAIPoetryCrew:
    """CrewAIPoetryCrew crew."""

    agents: List[BaseAgent]
    tasks: List[Task]
    models: List[BaseModel]
    stage_outputs: List[dict[str, Any]]

    # Validation guardrails by model class name.
    guardrails: dict[str, ValidationGuardrail] = {}

    @before_kickoff
    def init_logging_and_state(self, inputs: dict[str, Any]) -> dict[str, Any]:
        self.models = []
        self.stage_outputs = []
        self.guardrails = {
            MuseModel.__name__: create_validation_guardrail_for_model(MuseModel),
            GardenerModel.__name__: create_validation_guardrail_for_model(GardenerModel),
            PoetModel.__name__: create_validation_guardrail_for_model(PoetModel),
            PsychologistModel.__name__: create_validation_guardrail_for_model(PsychologistModel),
            ArchitectModel.__name__: create_validation_guardrail_for_model(ArchitectModel),
            EditorModel.__name__: create_validation_guardrail_for_model(EditorModel),
            SentinelModel.__name__: create_validation_guardrail_for_model(SentinelModel),
            EvaluatorModel.__name__: create_validation_guardrail_for_model(EvaluatorModel),
            CriticModel.__name__: create_validation_guardrail_for_model(CriticModel),
            PublisherModel.__name__: create_validation_guardrail_for_model(PublisherModel),
        }
        return inputs

    def validate_output(self, output: Any, expected_model: type[BaseModel]) -> BaseModel:
        guardrail = self.guardrails.get(expected_model.__name__)
        if guardrail is None:
            raise RuntimeError(f"Missing validation guardrail for {expected_model.__name__}")
        return guardrail.validate(output)

    def record_validated_output(self, task_name: str, model: BaseModel) -> None:
        self.models.append(model)
        self.stage_outputs.append(
            {
                "task": task_name,
                "model_type": type(model).__name__,
                "output": model.model_dump(),
            }
        )

    @agent
    def muse(self) -> Agent:
        return MuseAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def gardener(self) -> Agent:
        return GardenerAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def poet(self) -> Agent:
        return PoetAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def psychologist(self) -> Agent:
        return PsychologistAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def architect(self) -> Agent:
        return ArchitectAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def editor(self) -> Agent:
        return EditorAgent(llm=llm, verbose=False, save_backstory=True)

    @agent
    def sentinel(self) -> Agent:
        return SentinelAgent(llm=llm, verbose=False, save_backstory=True)

    if EVALUATE:

        @agent
        def evaluator(self) -> Agent:
            return EvaluatorAgent(llm=llm, verbose=False, save_backstory=True)

    if INCLUDE_CRITIC_AND_PUBLISHER:

        @agent
        def critic(self) -> Agent:
            return CriticAgent(llm=llm, verbose=False, save_backstory=True)

        @agent
        def publisher(self) -> Agent:
            return PublisherAgent(
                llm=llm,
                tools=[PrintPoemAndReviewTool()],
                verbose=False,
                save_backstory=True,
            )

    @task
    def create_concepts(self) -> Task:
        return MuseTask(
            task_name="create-concepts",
            agent=self.muse(),
            save_description=True,
        )

    @task
    def sow_seeds(self) -> Task:
        return GardenerTask(
            agent=self.gardener(),
            task_name="sow-seeds",
            context=[self.create_concepts()],
            save_description=True,
        )

    @task
    def write_poem(self) -> Task:
        return PoetTask(
            agent=self.poet(),
            task_name="write-poem",
            context=[self.sow_seeds()],
            save_description=True,
        )

    @task
    def psychoanalyse_poem_not(self) -> Task:
        return PsychologistTask(
            agent=self.psychologist(),
            task_name="psychoanalyse-poem-not",
            context=[self.write_poem()],
            save_description=True,
        )

    @task
    def architect_poem_not(self) -> Task:
        return ArchitectTask(
            agent=self.architect(),
            task_name="architect-poem-not",
            context=[self.psychoanalyse_poem_not()],
            save_description=True,
        )

    @task
    def edit_poem_not(self) -> Task:
        return EditorTask(
            agent=self.editor(),
            task_name="edit-poem-not",
            context=[self.architect_poem_not()],
            save_description=True,
        )

    @task
    def screen_poem_not(self) -> Task:
        return SentinelTask(
            agent=self.sentinel(),
            task_name="screen-poem-not",
            context=[self.edit_poem_not()],
            save_description=True,
        )

    @task
    def revise_poem_not(self) -> Task:
        return PoetTask(
            agent=self.poet(),
            task_name="revise-poem-not",
            context=[self.edit_poem_not()],
            save_description=True,
        )

    if EVALUATE:

        @task
        def evaluate_poem_not(self) -> Task:
            return EvaluatorTask(
                agent=self.evaluator(),
                task_name="evaluate-poem-not",
                context=[self.write_poem(), self.revise_poem_not()],
                save_description=True,
            )

    @task
    def psychoanalyse_poem_one(self) -> Task:
        return PsychologistTask(
            agent=self.psychologist(),
            task_name="psychoanalyse-poem-one",
            context=[self.revise_poem_not()],
            save_description=True,
        )

    @task
    def architect_poem_one(self) -> Task:
        return ArchitectTask(
            agent=self.architect(),
            task_name="architect-poem-one",
            context=[self.psychoanalyse_poem_one()],
            save_description=True,
        )

    @task
    def edit_poem_one(self) -> Task:
        return EditorTask(
            agent=self.editor(),
            task_name="edit-poem-one",
            context=[self.architect_poem_one()],
            save_description=True,
        )

    @task
    def screen_poem_one(self) -> Task:
        return SentinelTask(
            agent=self.sentinel(),
            task_name="screen-poem-one",
            context=[self.edit_poem_one()],
            save_description=True,
        )

    @task
    def revise_poem_one(self) -> Task:
        return PoetTask(
            agent=self.poet(),
            task_name="revise-poem-one",
            context=[self.edit_poem_one()],
            save_description=True,
        )

    if EVALUATE:

        @task
        def evaluate_poem_one(self) -> Task:
            return EvaluatorTask(
                agent=self.evaluator(),
                task_name="evaluate-poem-one",
                context=[self.revise_poem_not(), self.revise_poem_one()],
                save_description=True,
            )

    @task
    def psychoanalyse_poem_two(self) -> Task:
        return PsychologistTask(
            agent=self.psychologist(),
            task_name="psychoanalyse-poem-two",
            context=[self.revise_poem_one()],
            save_description=True,
        )

    @task
    def architect_poem_two(self) -> Task:
        return ArchitectTask(
            agent=self.architect(),
            task_name="architect-poem-two",
            context=[self.psychoanalyse_poem_two()],
            save_description=True,
        )

    @task
    def edit_poem_two(self) -> Task:
        return EditorTask(
            agent=self.editor(),
            task_name="edit-poem-two",
            context=[self.architect_poem_two()],
            save_description=True,
        )

    @task
    def screen_poem_two(self) -> Task:
        return SentinelTask(
            agent=self.sentinel(),
            task_name="screen-poem-two",
            context=[self.edit_poem_two()],
            save_description=True,
        )

    @task
    def revise_poem_two(self) -> Task:
        return PoetTask(
            agent=self.poet(),
            task_name="revise-poem-two",
            context=[self.edit_poem_two()],
            save_description=True,
        )

    if EVALUATE:

        @task
        def evaluate_poem_two(self) -> Task:
            return EvaluatorTask(
                agent=self.evaluator(),
                task_name="evaluate-poem-two",
                context=[self.revise_poem_one(), self.revise_poem_two()],
                save_description=True,
            )

    @task
    def psychoanalyse_poem_three(self) -> Task:
        return PsychologistTask(
            agent=self.psychologist(),
            task_name="psychoanalyse-poem-three",
            context=[self.revise_poem_two()],
            save_description=True,
        )

    @task
    def architect_poem_three(self) -> Task:
        return ArchitectTask(
            agent=self.architect(),
            task_name="architect-poem-three",
            context=[self.psychoanalyse_poem_three()],
            save_description=True,
        )

    @task
    def edit_poem_three(self) -> Task:
        return EditorTask(
            agent=self.editor(),
            task_name="edit-poem-three",
            context=[self.architect_poem_three()],
            save_description=True,
        )

    @task
    def screen_poem_three(self) -> Task:
        return SentinelTask(
            agent=self.sentinel(),
            task_name="screen-poem-three",
            context=[self.edit_poem_three()],
            save_description=True,
        )

    @task
    def finalise_poem(self) -> Task:
        return PoetTask(
            agent=self.poet(),
            task_name="finalise-poem",
            context=[self.edit_poem_three()],
            save_description=True,
        )

    if EVALUATE:

        @task
        def evaluate_poem_three(self) -> Task:
            return EvaluatorTask(
                agent=self.evaluator(),
                task_name="evaluate-poem-three",
                context=[self.revise_poem_two(), self.finalise_poem()],
                save_description=True,
            )

        @task
        def evaluate_poem(self) -> Task:
            return EvaluatorTask(
                agent=self.evaluator(),
                task_name="evaluate-poem",
                context=[self.write_poem(), self.finalise_poem()],
                save_description=True,
            )

    if INCLUDE_CRITIC_AND_PUBLISHER:

        @task
        def review_poem(self) -> Task:
            return CriticTask(
                agent=self.critic(),
                task_name="review-poem",
                context=[self.finalise_poem()],
            )

        @task
        def publish_poem(self) -> Task:
            return PublisherTask(
                agent=self.publisher(),
                task_name="publish-poem-and-review",
                context=[self.finalise_poem(), self.review_poem()],
            )

    @crew
    def crew(self) -> Crew:
        """Creates the CrewAIPoetryCrew crew."""
        return Crew(
            agents=self.agents,
            tasks=self.tasks,
            process=Process.sequential,
            verbose=True,
        )
