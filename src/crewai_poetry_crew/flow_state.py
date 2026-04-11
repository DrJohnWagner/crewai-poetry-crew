"""
Typed Flow state for the poetry pipeline.

This module defines the PoemFlowState Pydantic model that serves as the
AUTHORITATIVE SOURCE OF TRUTH for pipeline execution state.

KEY PRINCIPLES:
- All task outputs are stored as complete Pydantic models (not extracted fields)
- The state is immutable and always available for inspection
- Eliminates reliance on log-based reconstruction
- Framework-native observability is secondary and informational
- If it matters for understanding execution, it must be in this state

STORAGE PATTERN:
- muse_output: Complete MuseModel
- gardener_output: Complete GardenerModel
- poet_outputs: Dict of complete PoetModels by stage
- psychologist_outputs, architect_outputs, editor_outputs, sentinel_outputs: 
  Complete models by iteration (not, one, two, three)
- evaluator_outputs: List of all EvaluatorModels
- critic_output, publisher_output: Complete final-stage models

This design ensures the state can be serialized, audited, and replayed
without external dependencies or log reconstruction.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field

from crewai_poetry_crew.utilities.models import (
    Concept, Seed, Poem, PsychologistNotes, ArchitectNotes, EditorNotes,
    EvaluatorModel, MuseModel, GardenerModel, PoetModel,
    PsychologistModel, ArchitectModel, EditorModel, SentinelModel,
    CriticModel, PublisherModel
)


class PoemFlowState(BaseModel):
    """
    Complete, typed state representation of the poetry pipeline.
    
    This model serves as the SINGLE SOURCE OF TRUTH for:
    - All stage outputs (stored as Pydantic models from each agent)
    - Current poem composition and versions
    - Analysis and feedback from each agent at each iteration
    - Evaluation metrics
    - Foundational data (concepts, seeds)
    
    The state is updated as each task completes and provides COMPLETE VISIBILITY
    into the pipeline without relying on log reconstruction. State is immutable
    and always available - logging is secondary and optional.
    
    Key principle: If it matters, it's in this state object.
    """
    
    # ===== FOUNDATION STAGE OUTPUTS =====
    muse_output: Optional[MuseModel] = Field(
        None,
        description="Complete Muse model output with concepts"
    )
    gardener_output: Optional[GardenerModel] = Field(
        None,
        description="Complete Gardener model output with seeds"
    )
    
    # ===== POEM COMPOSITION HISTORY =====
    # Store complete PoetModel outputs at each stage for full audit trail
    poet_outputs: Dict[str, PoetModel] = Field(
        default_factory=dict,
        description="Complete Poet model outputs by stage (initial, not, one, two, three, finalise)"
    )
    current_poem: Optional[Poem] = Field(
        None,
        description="The most recent poem composition (convenience accessor)"
    )
    
    # ===== ANALYSIS HISTORY BY ITERATION =====
    # Store complete models (not just extracted fields) for each iteration
    psychologist_outputs: Dict[str, PsychologistModel] = Field(
        default_factory=dict,
        description="Complete Psychologist model outputs by iteration (not, one, two, three)"
    )
    architect_outputs: Dict[str, ArchitectModel] = Field(
        default_factory=dict,
        description="Complete Architect model outputs by iteration"
    )
    editor_outputs: Dict[str, EditorModel] = Field(
        default_factory=dict,
        description="Complete Editor model outputs by iteration"
    )
    sentinel_outputs: Dict[str, SentinelModel] = Field(
        default_factory=dict,
        description="Complete Sentinel model outputs by iteration (forbidde words per iteration)"
    )
    
    # Convenience accessors for latest outputs
    latest_psychologist_notes: Optional[PsychologistNotes] = Field(
        None,
        description="Most recent psychologist analysis (from latest output model)"
    )
    latest_architect_notes: Optional[ArchitectNotes] = Field(
        None,
        description="Most recent architect review (from latest output model)"
    )
    latest_editor_notes: Optional[EditorNotes] = Field(
        None,
        description="Most recent editor feedback (from latest output model)"
    )
    latest_forbidden_words: Optional[List[str]] = Field(
        None,
        description="Most recent forbidden words (from latest output model)"
    )
    
    # ===== EVALUATION RESULTS =====
    evaluator_outputs: List[EvaluatorModel] = Field(
        default_factory=list,
        description="Complete history of all evaluator outputs"
    )
    latest_evaluation: Optional[EvaluatorModel] = Field(
        None,
        description="Most recent evaluation result"
    )
    
    # ===== OPTIONAL: CRITIC & PUBLISHER =====
    critic_output: Optional[CriticModel] = Field(
        None,
        description="Complete Critic model output"
    )
    publisher_output: Optional[PublisherModel] = Field(
        None,
        description="Complete Publisher model output"
    )
    
    # ===== EXECUTION METADATA =====
    execution_stage: str = Field(
        "initialized",
        description="Current execution stage"
    )
    completed_tasks: List[str] = Field(
        default_factory=list,
        description="List of completed task names in execution order"
    )
    
    class Config:
        """Pydantic configuration for PoemFlowState"""
        validate_assignment = True
        
    # ===== UPDATE METHODS: STORE COMPLETE MODELS =====
    
    def update_from_muse(self, model: MuseModel) -> None:
        """Store complete Muse output"""
        self.muse_output = model
        self.execution_stage = "concepts_created"
        self.completed_tasks.append("create_concepts")
    
    def update_from_gardener(self, model: GardenerModel) -> None:
        """Store complete Gardener output"""
        self.gardener_output = model
        self.execution_stage = "seeds_sown"
        self.completed_tasks.append("sow_seeds")
    
    def update_from_poet(self, model: PoetModel, iteration: str = "initial") -> None:
        """Store complete Poet output and update current poem"""
        self.poet_outputs[iteration] = model
        self.current_poem = model.poem
        self.execution_stage = f"poem_composed_{iteration}"
        task_name = "write_poem" if iteration == "initial" else f"revise_poem_{iteration}"
        self.completed_tasks.append(task_name)
    
    def update_from_psychologist(self, model: PsychologistModel, iteration: str) -> None:
        """Store complete Psychologist output"""
        self.psychologist_outputs[iteration] = model
        self.latest_psychologist_notes = model.psychologist_notes
        self.completed_tasks.append(f"psychoanalyse_poem_{iteration}")
    
    def update_from_architect(self, model: ArchitectModel, iteration: str) -> None:
        """Store complete Architect output"""
        self.architect_outputs[iteration] = model
        self.latest_architect_notes = model.architect_notes
        self.completed_tasks.append(f"architect_poem_{iteration}")
    
    def update_from_editor(self, model: EditorModel, iteration: str) -> None:
        """Store complete Editor output"""
        self.editor_outputs[iteration] = model
        self.latest_editor_notes = model.editor_notes
        self.completed_tasks.append(f"edit_poem_{iteration}")
    
    def update_from_sentinel(self, model: SentinelModel, iteration: str) -> None:
        """Store complete Sentinel output"""
        self.sentinel_outputs[iteration] = model
        self.latest_forbidden_words = model.forbidden_new_words
        self.completed_tasks.append(f"screen_poem_{iteration}")
    
    def update_from_evaluator(self, model: EvaluatorModel) -> None:
        """Store complete Evaluator output"""
        self.evaluator_outputs.append(model)
        self.latest_evaluation = model
        # Auto-detect which evaluation task this was
        eval_count = len(self.evaluator_outputs)
        if eval_count <= 4:
            iteration = ['not', 'one', 'two', 'three'][eval_count - 1]
            task_name = f"evaluate_poem_{iteration}"
        else:
            task_name = "evaluate_poem"
        self.completed_tasks.append(task_name)
    
    def update_from_critic(self, model: CriticModel) -> None:
        """Store complete Critic output"""
        self.critic_output = model
        self.completed_tasks.append("review_poem")
    
    def update_from_publisher(self, model: PublisherModel) -> None:
        """Store complete Publisher output"""
        self.publisher_output = model
        self.execution_stage = "published"
        self.completed_tasks.append("publish_poem")
    
    def advance_stage(self, stage: str) -> None:
        """Advance to a new execution stage"""
        self.execution_stage = stage
    
    def summary(self) -> dict:
        """
        Return a summary of the current state.
        
        Useful for logging and debugging without materializing full state.
        """
        return {
            'stage': self.execution_stage,
            'has_muse_output': self.muse_output is not None,
            'has_gardener_output': self.gardener_output is not None,
            'poet_stages': list(self.poet_outputs.keys()),
            'current_poem_version': self.current_poem.version if self.current_poem else None,
            'iterations_analyzed': list(self.psychologist_outputs.keys()),
            'total_evaluations': len(self.evaluator_outputs),
            'has_critic_output': self.critic_output is not None,
            'has_publisher_output': self.publisher_output is not None,
            'completed_tasks_count': len(self.completed_tasks),
        }
