"""
Flow-based orchestration for the poetry pipeline.

This module implements a Flow-based orchestrator for the poetry workflow
that wraps the existing crew functionality while preserving execution order,
agent-to-agent semantics, and task dependencies.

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

logger = logging.getLogger("crewai")


class PoemFlowOrchestrator:
    """
    Flow-based orchestrator for the poetry pipeline.
    
    Wraps the existing CrewAIPoetryCrew workflow in a structured orchestration
    pattern while maintaining exact execution order and task dependencies.
    
    This is a minimal wrapper that preserves all existing behavior while
    providing a Flow-like orchestration interface.
    """
    
    def __init__(self):
        """Initialize the orchestrator with crew reference."""
        self.crew = CrewAIPoetryCrew()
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
            logger.info(f"[FLOW ORCHESTRATOR] Poetry pipeline completed successfully. Total outputs: {len(self.crew.models)}")
            
            # Return aggregated results
            return {
                'status': 'success',
                'models': self.crew.models,
                'filename': self.crew.filename,
                'total_outputs': len(self.crew.models),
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
            
            # Delegate to crew's output handling (which includes validation guardrails)
            if hasattr(self.crew, 'write_output_as_json'):
                self.crew.write_output_as_json(output)
        except Exception as e:
            logger.error(f"[FLOW OUTPUT ERROR] Failed to capture output from {task.name}: {e}")
            raise


# Alias for compatibility
PoemFlow = PoemFlowOrchestrator
