# CrewAI Poetry Pipeline

A multi-agent poetry-generation pipeline with strict structured outputs, explicit custom orchestration, and state-first execution.

## What It Does

The pipeline keeps the existing research workflow and task order:

1. `Muse` creates concepts from the prompt.
2. `Gardener` derives seeds.
3. `Poet` writes the initial poem.
4. Iteration cycles (`not`, `one`, `two`, `three`) run:
   `Psychologist -> Architect -> Editor -> Sentinel -> Poet`.
5. `Evaluator` compares versions (enabled by config).
6. `Critic` and `Publisher` are optional (enabled by config).

## Architecture

### Orchestration

`src/crewai_poetry_crew/poem_flow.py` implements one orchestration model: `PoemFlowOrchestrator`.

- No hybrid Flow/Crew mode toggle.
- Tasks execute in fixed sequence.
- Validation failure triggers real task regeneration (re-execution), up to configured retry limit.
- Exhausted retries fail loudly and stop the run.

### Structured Outputs

All tasks use `output_pydantic=<Model>` contracts. The model layer is organized under:

- `src/crewai_poetry_crew/utilities/model_layer/domain_models.py`
- `src/crewai_poetry_crew/utilities/model_layer/agent_output_models.py`
- `src/crewai_poetry_crew/utilities/model_layer/evaluation_models.py`
- `src/crewai_poetry_crew/utilities/model_layer/state_models.py`

`src/crewai_poetry_crew/utilities/models.py` remains as a compatibility re-export.

### State Ownership

`src/crewai_poetry_crew/flow_state.py` is the authoritative source of truth during execution.

It owns:
- current poem
- per-stage/per-iteration specialist outputs
- evaluation outputs
- execution metadata
- stage snapshots captured during execution

Observability (`src/crewai_poetry_crew/utilities/poem_event_listener.py`) is telemetry only.

## Configuration

Runtime and experiment configuration is externalized in:

`src/crewai_poetry_crew/config/runtime.yaml`

Includes:
- orchestration mode and retry count
- persona id
- prompt
- model selection and temperature
- run flags (evaluation, optional publisher path)
- output directory

Override config path with:

```bash
export POETRY_CREW_CONFIG=/path/to/runtime.yaml
```

## Run

```bash
python -m crewai_poetry_crew.main
```

## Run Artifacts

Each run writes deterministic artifacts under:

`runs/<run_id>/`

- `run_configuration.json`
- `stage_outputs.json`
- `task_trace.json`
- `state_current.json`
- `final_state.json`
- `evaluation_outputs.json`
- `final_poem.txt` (when a poem is available)

## Notes

- Prompt-level JSON contract scaffolding has been removed.
- Structured contracts are code-defined via Pydantic, not hand-maintained JSON examples.
- Event logs do not replace state.
