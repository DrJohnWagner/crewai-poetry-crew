"""Custom orchestration for the poetry pipeline.

This module provides one explicit orchestration model: a custom orchestrator
with state-first execution and model-validated task retries.
"""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from crewai_poetry_crew.crew import CrewAIPoetryCrew
from crewai_poetry_crew.flow_state import PoemFlowState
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

logger = logging.getLogger("crewai")


class PoemFlowOrchestrator:
    """Custom orchestrator with real retry semantics and state-first execution."""

    def __init__(self):
        self.crew = CrewAIPoetryCrew()
        self.state = PoemFlowState()
        self._task_history: list[dict[str, Any]] = []
        self._config = get_runtime_config()
        self._max_task_retries = self._config.orchestration.max_task_retries
        self._run_dir: Path | None = None

    def kickoff(self, inputs: dict[str, Any]) -> dict[str, Any]:
        if self._config.orchestration.mode != "custom_orchestrator":
            raise RuntimeError(
                "Only custom_orchestrator mode is supported in this refactor. "
                f"Configured mode: {self._config.orchestration.mode}"
            )

        run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.state = PoemFlowState(run_id=run_id, run_started_at=_utc_now())
        inputs = self.crew.init_logging_and_state(inputs)
        self._initialize_run_artifacts(inputs)

        try:
            self.state.advance_stage("foundation")
            self._execute_stage(["create_concepts", "sow_seeds"])

            self.state.advance_stage("initial_composition")
            self._execute_stage(["write_poem"])

            self.state.advance_stage("iteration_not")
            self._execute_refinement_cycle("not")

            self.state.advance_stage("iteration_one")
            self._execute_refinement_cycle("one")

            self.state.advance_stage("iteration_two")
            self._execute_refinement_cycle("two")

            self.state.advance_stage("iteration_three")
            self._execute_refinement_subtasks("three")
            self._execute_stage(["finalise_poem"])
            self._execute_optional_tasks(["evaluate_poem_three"])

            self.state.advance_stage("final_evaluation")
            self._execute_optional_tasks(["evaluate_poem"])

            self.state.advance_stage("optional_publication")
            self._execute_optional_tasks(["review_poem", "publish_poem"])

            self.state.advance_stage("completed")
            self.state.run_completed_at = _utc_now()
            self._write_final_artifacts()

            return {
                "status": "success",
                "state": self.state,
                "models": self.crew.models,
                "total_outputs": len(self.crew.models),
                "state_summary": self.state.summary(),
                "run_dir": str(self._run_dir) if self._run_dir else None,
            }

        except Exception:
            self.state.advance_stage("failed")
            self.state.run_completed_at = _utc_now()
            self._write_final_artifacts()
            raise

    def _execute_stage(self, method_names: list[str]) -> None:
        for method_name in method_names:
            self._execute_task_with_retries(method_name)

    def _execute_refinement_cycle(self, iteration: str) -> None:
        self._execute_stage(
            [
                f"psychoanalyse_poem_{iteration}",
                f"architect_poem_{iteration}",
                f"edit_poem_{iteration}",
                f"screen_poem_{iteration}",
                f"revise_poem_{iteration}",
            ]
        )
        self._execute_optional_tasks([f"evaluate_poem_{iteration}"])

    def _execute_refinement_subtasks(self, iteration: str) -> None:
        self._execute_stage(
            [
                f"psychoanalyse_poem_{iteration}",
                f"architect_poem_{iteration}",
                f"edit_poem_{iteration}",
                f"screen_poem_{iteration}",
            ]
        )

    def _execute_optional_tasks(self, method_names: list[str]) -> None:
        for method_name in method_names:
            if hasattr(self.crew, method_name):
                self._execute_task_with_retries(method_name)

    def _execute_task_with_retries(self, method_name: str) -> None:
        task_method = getattr(self.crew, method_name)

        for attempt in range(1, self._max_task_retries + 1):
            task = task_method()
            expected_model = getattr(task, "output_pydantic", None)
            if expected_model is None:
                raise RuntimeError(f"Task '{task.name}' has no output_pydantic contract")

            try:
                output = task.execute()
                model = self.crew.validate_output(output, expected_model)
                self.crew.record_validated_output(task.name, model)
                self._update_state_from_model(model, task.name)
                self.state.record_snapshot(task.name, model)
                self._task_history.append(
                    {
                        "task": task.name,
                        "attempt": attempt,
                        "status": "success",
                        "timestamp": _utc_now(),
                    }
                )
                self._write_incremental_artifacts()
                return
            except Exception as exc:
                self._task_history.append(
                    {
                        "task": task.name,
                        "attempt": attempt,
                        "status": "failed",
                        "error": str(exc),
                        "timestamp": _utc_now(),
                    }
                )
                if attempt >= self._max_task_retries:
                    raise RuntimeError(
                        f"Task '{task.name}' failed validation/execution after "
                        f"{self._max_task_retries} attempts"
                    ) from exc
                logger.warning(
                    "[RETRY] %s attempt %s/%s failed: %s",
                    task.name,
                    attempt,
                    self._max_task_retries,
                    exc,
                )

    def _update_state_from_model(self, model: BaseModel, task_name: str) -> None:
        if isinstance(model, MuseModel):
            self.state.update_from_muse(model)
        elif isinstance(model, GardenerModel):
            self.state.update_from_gardener(model)
        elif isinstance(model, PoetModel):
            self.state.update_from_poet(model, self._extract_iteration(task_name))
        elif isinstance(model, PsychologistModel):
            self.state.update_from_psychologist(model, self._extract_iteration(task_name))
        elif isinstance(model, ArchitectModel):
            self.state.update_from_architect(model, self._extract_iteration(task_name))
        elif isinstance(model, EditorModel):
            self.state.update_from_editor(model, self._extract_iteration(task_name))
        elif isinstance(model, SentinelModel):
            self.state.update_from_sentinel(model, self._extract_iteration(task_name))
        elif isinstance(model, EvaluatorModel):
            self.state.update_from_evaluator(model)
        elif isinstance(model, CriticModel):
            self.state.update_from_critic(model)
        elif isinstance(model, PublisherModel):
            self.state.update_from_publisher(model)

    def _extract_iteration(self, task_name: str) -> str:
        for iteration in ["not", "one", "two", "three"]:
            if iteration in task_name:
                return iteration
        if "finalise" in task_name:
            return "finalise"
        return "initial"

    def _initialize_run_artifacts(self, inputs: dict[str, Any]) -> None:
        base_dir = Path(self._config.outputs.base_dir)
        self._run_dir = base_dir / (self.state.run_id or "run")
        self._run_dir.mkdir(parents=True, exist_ok=True)

        run_configuration = {
            "run_id": self.state.run_id,
            "started_at": self.state.run_started_at,
            "runtime_config": self._config.model_dump(),
            "inputs": inputs,
        }
        self._write_json("run_configuration.json", run_configuration)

    def _write_incremental_artifacts(self) -> None:
        self._write_json("stage_outputs.json", self.crew.stage_outputs)
        self._write_json("task_trace.json", self._task_history)
        self._write_json("state_current.json", self.state.model_dump())

    def _write_final_artifacts(self) -> None:
        self._write_incremental_artifacts()
        self._write_json("final_state.json", self.state.model_dump())
        self._write_json("evaluation_outputs.json", [
            output.model_dump() for output in self.state.evaluator_outputs
        ])

        if self.state.current_poem is not None:
            poem_lines = [self.state.current_poem.title, "", self.state.current_poem.text, ""]
            self._write_text("final_poem.txt", "\n".join(poem_lines))

    def _write_json(self, filename: str, payload: Any) -> None:
        if self._run_dir is None:
            return
        path = self._run_dir / filename
        with path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)

    def _write_text(self, filename: str, payload: str) -> None:
        if self._run_dir is None:
            return
        path = self._run_dir / filename
        path.write_text(payload, encoding="utf-8")


PoemFlow = PoemFlowOrchestrator


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()
