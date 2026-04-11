"""
Flow-based orchestration for the poetry pipeline.

This module implements a Flow-based orchestrator for the poetry workflow
that wraps the existing crew functionality while preserving execution order,
agent-to-agent semantics, and task dependencies.

The orchestrator uses PoemFlowState as the single source of truth for
pipeline state, replacing the need for offline log reconstruction.

The orchestrator maintains the exact same behavior as the sequential Crew process:
1. Concept creation (Muse)
2. Seed sowing (Gardener)
3. Initial poem composition (Poet)
4. Three iterative refinement cycles
5. Optional evaluation and review stages

Each stage includes psychological analysis, architectural review, editing, and sentinel screening.
"""

import logging
from typing import Dict, Any
from crewai_poetry_crew.crew import CrewAIPoetryCrew
from crewai_poetry_crew.flow_state import PoemFlowState
from crewai_poetry_crew.utilities.models import (
    MuseModel, GardenerModel, PoetModel, PsychologistModel,
    ArchitectModel, EditorModel, SentinelModel, EvaluatorModel,
    CriticModel, PublisherModel
)

logger = logging.getLogger("crewai")


class PoemFlowOrchestrator:
    """
    Flow-based orchestrator for the poetry pipeline.
    
    Wraps the existing CrewAIPoetryCrew workflow in a structured orchestration
    pattern while maintaining exact execution order and task dependencies.
    
    Uses PoemFlowState as the single source of truth for pipeline state,
    making state always available without offline log reconstruction.
    """
    
    def __init__(self):
        """Initialize the orchestrator with crew reference and flow state."""
        self.crew = CrewAIPoetryCrew()
        self.state = PoemFlowState()
        self._execution_state = {}
        self._task_history = []
    
    def kickoff(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute the poetry pipeline orchestration.
        
        Maintains the exact execution order through 8 major stages:
        1. Foundation: Concepts & Seeds
        2. Initial Composition: First Poem Draft
        3-6. Refinement Iterations: Not, One, Two, Three with analysis & review
        7. Final Evaluation
        8. Optional Critic Review & Publishing
        
        Args:
            inputs: Dictionary containing all input parameters for the pipeline
            
        Returns:
            Dictionary with execution results including final models and artifacts
        """
        logger.info("[FLOW ORCHESTRATOR START] Poetry pipeline initialization")
        
        # Initialize crew logging and validation guardrails
        inputs = self.crew.init_logging_and_state(inputs)
        
        # Store inputs in orchestrator state
        self._execution_state['inputs'] = inputs
        self._execution_state['models'] = []
        
        try:
            # ===== STAGE 1: Concepts & Seeds (Foundation) =====
            logger.info("[FLOW ORCHESTRATOR] Stage 1: Foundation - Concepts and Seeds")
            self._execute_stage([
                ('create_concepts', 'Muse: Create concepts'),
                ('sow_seeds', 'Gardener: Sow seeds'),
            ])
            
            # ===== STAGE 2: Initial Poem Composition =====
            logger.info("[FLOW ORCHESTRATOR] Stage 2: Initial Composition - First Poem Draft")
            self._execute_stage([
                ('write_poem', 'Poet: Write initial poem'),
            ])
            
            # ===== STAGE 3: Refinement Iteration "Not" =====
            logger.info("[FLOW ORCHESTRATOR] Stage 3: Refinement Iteration - Not")
            self._execute_refinement_cycle('not')
            
            # ===== STAGE 4: Refinement Iteration "One" =====
            logger.info("[FLOW ORCHESTRATOR] Stage 4: Refinement Iteration - One")
            self._execute_refinement_cycle('one')
            
            # ===== STAGE 5: Refinement Iteration "Two" =====
            logger.info("[FLOW ORCHESTRATOR] Stage 5: Refinement Iteration - Two")
            self._execute_refinement_cycle('two')
            
            # ===== STAGE 6: Refinement Iteration "Three" & Finalization =====
            logger.info("[FLOW ORCHESTRATOR] Stage 6: Refinement Iteration - Three & Finalization")
            self._execute_refinement_subtasks('three')
            self._execute_stage([
                ('finalise_poem', 'Poet: Finalize poem'),
            ])
            self._execute_optional_tasks([('evaluate_poem_three', 'Evaluator: Evaluate iteration three')])
            
            # ===== STAGE 7: Final Evaluation =====
            logger.info("[FLOW ORCHESTRATOR] Stage 7: Final Evaluation")
            self._execute_optional_tasks([('evaluate_poem', 'Evaluator: Final evaluation')])
            
            # ===== STAGE 8: Optional Critic Review & Publishing =====
            logger.info("[FLOW ORCHESTRATOR] Stage 8: Optional - Critic Review & Publishing")
            self._execute_optional_tasks([
                ('review_poem', 'Critic: Review poem'),
                ('publish_poem', 'Publisher: Publish poem'),
            ])
            
            # ===== ORCHESTRATION COMPLETION =====
            logger.info(f"[FLOW ORCHESTRATOR] Poetry pipeline completed successfully.")
            logger.info(f"[FLOW STATE SUMMARY] {self.state.summary()}")
            
            # Return aggregated results
            return {
                'status': 'success',
                'state': self.state,
                'models': self.crew.models,
                'filename': self.crew.filename,
                'total_outputs': len(self.crew.models),
                'state_summary': self.state.summary(),
            }
            
        except Exception as e:
            logger.error(f"[FLOW ORCHESTRATOR ERROR] Poetry pipeline failed: {e}")
            raise
    
    def _execute_stage(self, tasks: list) -> None:
        """
        Execute a list of tasks in sequence.
        
        Args:
            tasks: List of (method_name, description) tuples
        """
        for method_name, description in tasks:
            task_method = getattr(self.crew, method_name)
            task = task_method()
            logger.info(f"[FLOW EXECUTE] {description}")
            output = task.execute()
            self._capture_output(output, task)
    
    def _execute_refinement_cycle(self, iteration: str) -> None:
        """
        Execute a complete refinement cycle (Psych -> Arch -> Edit -> Screen -> Revise -> Eval).
        
        Args:
            iteration: The iteration name (not, one, two, three)
        """
        cycle_tasks = [
            (f'psychoanalyse_poem_{iteration}', f'Psychologist: Analyze poem {iteration}'),
            (f'architect_poem_{iteration}', f'Architect: Review poem {iteration}'),
            (f'edit_poem_{iteration}', f'Editor: Edit poem {iteration}'),
            (f'screen_poem_{iteration}', f'Sentinel: Screen poem {iteration}'),
            (f'revise_poem_{iteration}', f'Poet: Revise poem {iteration}'),
        ]
        
        self._execute_stage(cycle_tasks)
        
        # Evaluate iteration if available
        eval_task = f'evaluate_poem_{iteration}'
        self._execute_optional_tasks([(eval_task, f'Evaluator: Evaluate iteration {iteration}')])
    
    def _execute_refinement_subtasks(self, iteration: str) -> None:
        """
        Execute only the refinement subtasks (Psych -> Arch -> Edit -> Screen) without revision.
        
        Args:
            iteration: The iteration name
        """
        subtasks = [
            (f'psychoanalyse_poem_{iteration}', f'Psychologist: Analyze poem {iteration}'),
            (f'architect_poem_{iteration}', f'Architect: Review poem {iteration}'),
            (f'edit_poem_{iteration}', f'Editor: Edit poem {iteration}'),
            (f'screen_poem_{iteration}', f'Sentinel: Screen poem {iteration}'),
        ]
        
        self._execute_stage(subtasks)
    
    def _execute_optional_tasks(self, tasks: list) -> None:
        """
        Execute optional tasks (only if they exist).
        
        Args:
            tasks: List of (method_name, description) tuples
        """
        for method_name, description in tasks:
            if hasattr(self.crew, method_name):
                task_method = getattr(self.crew, method_name)
                task = task_method()
                logger.info(f"[FLOW EXECUTE] {description}")
                output = task.execute()
                self._capture_output(output, task)
    
    def _capture_output(self, output, task) -> None:
        """
        Capture task output using the crew's callback mechanism.
        
        Updates PoemFlowState with new data from each task output before
        delegating to crew's validation and logging infrastructure.
        
        Args:
            output: The task output to process
            task: The task that was executed
        """
        try:
            # Track task execution
            self._task_history.append({
                'task': task.name,
                'status': 'executed',
            })
            
            # Extract the pydantic model from the output
            model = getattr(output, "pydantic", None)
            if model is not None:
                # Update state based on model type
                self._update_state_from_model(model, task.name)
            
            # Delegate to crew's output handling (which includes validation guardrails)
            if hasattr(self.crew, 'write_output_as_json'):
                self.crew.write_output_as_json(output)
        except Exception as e:
            logger.error(f"[FLOW OUTPUT ERROR] Failed to capture output from {task.name}: {e}")
            raise
    
    def _update_state_from_model(self, model: Any, task_name: str) -> None:
        """
        Update PoemFlowState based on the model type and task name.
        
        Args:
            model: The pydantic model output from the task
            task_name: The name of the task that produced the model
        """
        try:
            if isinstance(model, MuseModel):
                self.state.update_from_muse(model)
                logger.info(f"[STATE UPDATE] Muse concepts: {len(model.concepts)} concepts")
            
            elif isinstance(model, GardenerModel):
                self.state.update_from_gardener(model)
                logger.info(f"[STATE UPDATE] Gardener seeds: {len(model.seeds)} seeds")
            
            elif isinstance(model, PoetModel):
                # Determine iteration from task name
                iteration = self._extract_iteration(task_name)
                self.state.update_from_poet(model, iteration)
                logger.info(f"[STATE UPDATE] Poet poem v{model.poem.version}: {model.poem.title}")
            
            elif isinstance(model, PsychologistModel):
                iteration = self._extract_iteration(task_name)
                self.state.update_from_psychologist(model, iteration)
                logger.info(f"[STATE UPDATE] Psychologist analysis for iteration {iteration}")
            
            elif isinstance(model, ArchitectModel):
                iteration = self._extract_iteration(task_name)
                self.state.update_from_architect(model, iteration)
                logger.info(f"[STATE UPDATE] Architect review for iteration {iteration}")
            
            elif isinstance(model, EditorModel):
                iteration = self._extract_iteration(task_name)
                self.state.update_from_editor(model, iteration)
                logger.info(f"[STATE UPDATE] Editor feedback for iteration {iteration}")
            
            elif isinstance(model, SentinelModel):
                iteration = self._extract_iteration(task_name)
                self.state.update_from_sentinel(model, iteration)
                logger.info(f"[STATE UPDATE] Sentinel screening for iteration {iteration}")
            
            elif isinstance(model, EvaluatorModel):
                self.state.update_from_evaluator(model)
                logger.info(f"[STATE UPDATE] Evaluation: v{model.version_a} vs v{model.version_b}")
            
            elif isinstance(model, CriticModel):
                self.state.update_from_critic(model)
                logger.info(f"[STATE UPDATE] Critic review received")
            
            elif isinstance(model, PublisherModel):
                self.state.update_from_publisher(model)
                logger.info(f"[STATE UPDATE] Poem published to {model.file_path}")
        
        except Exception as e:
            logger.warning(f"[STATE UPDATE WARNING] Failed to update state for {type(model).__name__}: {e}")
    
    def _extract_iteration(self, task_name: str) -> str:
        """
        Extract iteration name from task name.
        
        Examples:
            'psychoanalyse_poem_not' -> 'not'
            'edit_poem_one' -> 'one'
            'revise_poem_two' -> 'two'
            'write_poem' -> 'initial'
        
        Args:
            task_name: The full task name
            
        Returns:
            The iteration name (not, one, two, three, or initial)
        """
        for iteration in ['not', 'one', 'two', 'three']:
            if iteration in task_name:
                return iteration
        return 'initial'


# Alias for compatibility
PoemFlow = PoemFlowOrchestrator
