# Second-Pass Refactor Notes

## What Changed

### 1. Legacy JSON scaffolding removed

Removed prompt-contract helpers and JSON-example machinery from `src/crewai_poetry_crew/utilities/globals.py`:
- `JSON_EXAMPLES` / `DEPRECATED_JSON_EXAMPLES`
- `EXPECTED_OUTPUT(...)`
- `STRUCTURED_OUTPUT_INSTRUCTION`
- `STRUCTURED_OUTPUT_LIMITATION`
- all `EXTRACT_*` JSON-contract helper strings

`globals.py` now provides only shared substitution values needed by YAML templates (guardrails, count settings, and model field lists).

### 2. Pydantic as sole contract

- All task factories continue to declare `output_pydantic=<Model>`.
- Orchestrator now validates each task result against the task's `output_pydantic` model before state mutation.
- Downstream stages consume typed models from state; no pseudo-JSON parsing path remains.

### 3. Real validation + retry semantics

- `validation_guardrails.py` now validates a **single attempt** and raises on invalid output.
- `PoemFlowOrchestrator` performs real retries by re-executing the task (`task.execute()`) up to `max_task_retries` from runtime config.
- Invalid payloads are never written into authoritative state.
- Retry exhaustion raises explicit hard failure.

### 4. Single orchestration model selected

Chosen model: **Option A, custom orchestrator**.

- `main.py` now runs through `PoemFlowOrchestrator` only.
- Removed hybrid `USE_FLOW` branching behavior from runtime entrypoint.
- `poem_flow.py` now owns execution order, retries, validation gatekeeping, and artifact writing.

### 5. State ownership made explicit

`PoemFlowState` now owns:
- poem history + current poem
- specialist outputs by iteration
- evaluator outputs
- execution metadata (`run_id`, timestamps, stage)
- in-execution stage snapshots (`stage_history`)

State updates happen only after validation passes.

### 6. Offline reconstruction pattern removed from runtime path

- Runtime no longer depends on post-hoc reconstruction from logs.
- Snapshots are captured during execution via `record_snapshot(...)`.
- Final state is serialized directly from authoritative state.

### 7. `main.py` cleaned into runner

- Removed hard-coded persona and prompt from code.
- Removed stale placeholder input topic logic.
- Added `build_inputs()` driven by external runtime config and persona file.
- `run()` now constructs inputs, runs orchestrator, and returns result.

### 8. Experiment configuration externalized

Added `src/crewai_poetry_crew/config/runtime.yaml` and `utilities/runtime_config.py`.
Externalized:
- persona id
- prompt
- model selection/temperature/verbosity
- orchestration mode and retry count
- run flags (evaluation, publisher path)
- output base directory
- core iteration/count settings (concept count, review length, etc.)

### 9. Task definition coercion audit

Updated task YAML output sections to remove rigid JSON-format coercion language and redundant schema re-descriptions while preserving semantic constraints and role behavior.

### 10. Model-layer organization cleanup

Created structured model package:
- `utilities/model_layer/domain_models.py`
- `utilities/model_layer/agent_output_models.py`
- `utilities/model_layer/evaluation_models.py`
- `utilities/model_layer/state_models.py`

Kept `utilities/models.py` as compatibility re-export.

### 11. Typing/discriminator normalization

- Normalized most model `type` fields to `Literal[...]` in the new model-layer modules.
- Preserved existing field meanings and conceptual distinctions.

### 12. Serialization boundary standardization

Run artifacts now serialize from Pydantic model dumps:
- stage outputs
- state snapshots/current/final state
- evaluation outputs
- final poem
- run configuration

### 13. Observability separation retained

`poem_event_listener.py` remains telemetry-only and does not mutate state.

### 14. Standardized run artifacts

Per-run output now lives in deterministic directory:
`runs/<run_id>/`

Files produced:
- `run_configuration.json`
- `stage_outputs.json`
- `task_trace.json`
- `state_current.json`
- `final_state.json`
- `evaluation_outputs.json`
- `final_poem.txt` (if available)

### 15. README rewritten

`README.md` now describes the post-refactor architecture, orchestration choice, model-layer organization, state ownership, configuration, and artifacts.

## What Was Intentionally Preserved

- Agent roles and responsibilities
- Task ordering and workflow semantics
- Iteration structure (`not`, `one`, `two`, `three` + finalise)
- Existing conceptual distinctions in model meaning
- Prompt/task semantic intent (only format-coercion text was reduced)

## Legacy JSON Scaffolding Fully Removed?

Yes. Prompt-level JSON contract helpers listed in Item 1 were fully removed from runtime code.

## Chosen Orchestration Model and Why

Chosen: **Custom orchestrator (Option A)**.

Reason: Existing code already had a custom orchestrator controlling sequencing. Completing that path cleanly (instead of keeping a hybrid toggle) enabled explicit retry control, state-first updates, and deterministic artifacts without changing research semantics.

## Retry Semantics Now

For each task:
1. execute task
2. validate against task `output_pydantic`
3. on failure, re-execute task until retry limit
4. if retries exhausted, raise hard failure
5. only validated outputs update state and artifacts

## Known Limitations / Follow-up

- Test suite cannot run end-to-end in this environment because `crewai` is not installed locally (`ModuleNotFoundError` during pytest startup).
- `python3 -m compileall src` reports an existing syntax error in `src/crewai_poetry_crew/utilities/generate_model_definition.py` that predates this refactor and is outside the new execution path.
