from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

import yaml
from pydantic import BaseModel, Field


class OrchestrationConfig(BaseModel):
    mode: str = Field("custom_orchestrator")
    max_task_retries: int = Field(3, ge=1)


class PersonaConfig(BaseModel):
    id: str


class ExperimentConfig(BaseModel):
    prompt: str
    review_length: str = "300-500"
    concepts: int = 5
    concept_sentences: str = "4-6"
    seed_sentences: str = "3-5"
    architect_notes: str = "4-7"


class ModelsConfig(BaseModel):
    primary: str
    temperature: float = 0.2
    verbose: bool = True


class RunConfig(BaseModel):
    evaluate: bool = True
    include_critic_and_publisher: bool = False


class OutputsConfig(BaseModel):
    base_dir: str = "runs"


class RuntimeConfig(BaseModel):
    orchestration: OrchestrationConfig
    persona: PersonaConfig
    experiment: ExperimentConfig
    models: ModelsConfig
    run: RunConfig
    outputs: OutputsConfig


DEFAULT_CONFIG_PATH = Path("src/crewai_poetry_crew/config/runtime.yaml")


@lru_cache(maxsize=1)
def get_runtime_config() -> RuntimeConfig:
    config_path = Path(os.getenv("POETRY_CREW_CONFIG", str(DEFAULT_CONFIG_PATH)))
    if not config_path.exists():
        raise FileNotFoundError(
            f"Runtime config not found at {config_path}. "
            "Set POETRY_CREW_CONFIG or create the default config file."
        )

    with config_path.open("r", encoding="utf-8") as fh:
        data = yaml.safe_load(fh) or {}

    return RuntimeConfig.model_validate(data)
