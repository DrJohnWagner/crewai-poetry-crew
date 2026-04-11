"""Typed execution state for the poetry pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional, List, Dict

from pydantic import BaseModel, Field

from crewai_poetry_crew.utilities.models import (
    ArchitectModel,
    ArchitectNotes,
    CriticModel,
    EditorModel,
    EditorNotes,
    EvaluatorModel,
    GardenerModel,
    MuseModel,
    Poem,
    PoetModel,
    PsychologistModel,
    PsychologistNotes,
    PublisherModel,
    SentinelModel,
)
from crewai_poetry_crew.utilities.model_layer.state_models import StageSnapshotModel


class PoemFlowState(BaseModel):
    """Authoritative state for one pipeline run."""

    run_id: Optional[str] = None
    run_started_at: Optional[str] = None
    run_completed_at: Optional[str] = None

    muse_output: Optional[MuseModel] = Field(None)
    gardener_output: Optional[GardenerModel] = Field(None)

    poet_outputs: Dict[str, PoetModel] = Field(default_factory=dict)
    current_poem: Optional[Poem] = Field(None)

    psychologist_outputs: Dict[str, PsychologistModel] = Field(default_factory=dict)
    architect_outputs: Dict[str, ArchitectModel] = Field(default_factory=dict)
    editor_outputs: Dict[str, EditorModel] = Field(default_factory=dict)
    sentinel_outputs: Dict[str, SentinelModel] = Field(default_factory=dict)

    latest_psychologist_notes: Optional[PsychologistNotes] = Field(None)
    latest_architect_notes: Optional[ArchitectNotes] = Field(None)
    latest_editor_notes: Optional[EditorNotes] = Field(None)
    latest_forbidden_words: Optional[List[str]] = Field(None)

    evaluator_outputs: List[EvaluatorModel] = Field(default_factory=list)
    latest_evaluation: Optional[EvaluatorModel] = Field(None)

    critic_output: Optional[CriticModel] = Field(None)
    publisher_output: Optional[PublisherModel] = Field(None)

    execution_stage: str = Field("initialized")
    completed_tasks: List[str] = Field(default_factory=list)
    stage_history: List[StageSnapshotModel] = Field(default_factory=list)

    class Config:
        validate_assignment = True

    def update_from_muse(self, model: MuseModel) -> None:
        self.muse_output = model
        self.execution_stage = "concepts_created"
        self.completed_tasks.append("create_concepts")

    def update_from_gardener(self, model: GardenerModel) -> None:
        self.gardener_output = model
        self.execution_stage = "seeds_sown"
        self.completed_tasks.append("sow_seeds")

    def update_from_poet(self, model: PoetModel, iteration: str = "initial") -> None:
        self.poet_outputs[iteration] = model
        self.current_poem = model.poem
        self.execution_stage = f"poem_composed_{iteration}"
        if iteration == "initial":
            task_name = "write_poem"
        elif iteration == "finalise":
            task_name = "finalise_poem"
        else:
            task_name = f"revise_poem_{iteration}"
        self.completed_tasks.append(task_name)

    def update_from_psychologist(self, model: PsychologistModel, iteration: str) -> None:
        self.psychologist_outputs[iteration] = model
        self.latest_psychologist_notes = model.psychologist_notes
        self.completed_tasks.append(f"psychoanalyse_poem_{iteration}")

    def update_from_architect(self, model: ArchitectModel, iteration: str) -> None:
        self.architect_outputs[iteration] = model
        self.latest_architect_notes = model.architect_notes
        self.completed_tasks.append(f"architect_poem_{iteration}")

    def update_from_editor(self, model: EditorModel, iteration: str) -> None:
        self.editor_outputs[iteration] = model
        self.latest_editor_notes = model.editor_notes
        self.completed_tasks.append(f"edit_poem_{iteration}")

    def update_from_sentinel(self, model: SentinelModel, iteration: str) -> None:
        self.sentinel_outputs[iteration] = model
        self.latest_forbidden_words = model.forbidden_new_words
        self.completed_tasks.append(f"screen_poem_{iteration}")

    def update_from_evaluator(self, model: EvaluatorModel) -> None:
        self.evaluator_outputs.append(model)
        self.latest_evaluation = model
        eval_count = len(self.evaluator_outputs)
        if eval_count <= 4:
            iteration = ["not", "one", "two", "three"][eval_count - 1]
            task_name = f"evaluate_poem_{iteration}"
        else:
            task_name = "evaluate_poem"
        self.completed_tasks.append(task_name)

    def update_from_critic(self, model: CriticModel) -> None:
        self.critic_output = model
        self.completed_tasks.append("review_poem")

    def update_from_publisher(self, model: PublisherModel) -> None:
        self.publisher_output = model
        self.execution_stage = "published"
        self.completed_tasks.append("publish_poem")

    def record_snapshot(self, task_name: str, model: BaseModel) -> None:
        self.stage_history.append(
            StageSnapshotModel(
                task_name=task_name,
                model_type=type(model).__name__,
                created_at=datetime.now(timezone.utc).isoformat(),
                summary=self._snapshot_summary(model),
            )
        )

    def advance_stage(self, stage: str) -> None:
        self.execution_stage = stage

    def summary(self) -> dict:
        return {
            "run_id": self.run_id,
            "stage": self.execution_stage,
            "has_muse_output": self.muse_output is not None,
            "has_gardener_output": self.gardener_output is not None,
            "poet_stages": list(self.poet_outputs.keys()),
            "current_poem_version": self.current_poem.version if self.current_poem else None,
            "iterations_analyzed": list(self.psychologist_outputs.keys()),
            "total_evaluations": len(self.evaluator_outputs),
            "has_critic_output": self.critic_output is not None,
            "has_publisher_output": self.publisher_output is not None,
            "completed_tasks_count": len(self.completed_tasks),
            "snapshots": len(self.stage_history),
        }

    def _snapshot_summary(self, model: BaseModel) -> str:
        if isinstance(model, PoetModel):
            return f"poem_v{model.poem.version}:{model.poem.title}"
        if isinstance(model, MuseModel):
            return f"concepts={len(model.concepts)}"
        if isinstance(model, GardenerModel):
            return f"seeds={len(model.seeds)}"
        if isinstance(model, SentinelModel):
            return f"forbidden_words={len(model.forbidden_new_words)}"
        if isinstance(model, EvaluatorModel):
            return f"eval_{model.version_a}_vs_{model.version_b}"
        return type(model).__name__
