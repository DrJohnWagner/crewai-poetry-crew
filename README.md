# CrewAI Poetry Pipeline

An experimental multi-agent research pipeline that models the process of writing and refining a poem. Ten specialised agents collaborate across four iterative refinement cycles, each contributing analysis, structural critique, editorial notes, and evaluation before the poem is finalised.

Built with [CrewAI](https://crewai.com) 1.9.x. Structured outputs are enforced via Pydantic throughout; all agent outputs are validated before being passed downstream.

> **Dependency note (Intel Mac):** crewai 1.10+ requires `lancedb>=0.29.2`, which has no Intel macOS x86_64 wheels. This project is currently capped at 1.9.3 on Intel Mac. Track [crewAIInc/crewAI#5327](https://github.com/crewAIInc/crewAI/issues/5327) — once lancedb is made optional (PRs [#5046](https://github.com/crewAIInc/crewAI/pull/5046) and [#5328](https://github.com/crewAIInc/crewAI/pull/5328) are open), remove `constraint-dependencies` from `pyproject.toml` and raise the crewai floor.

---

## Pipeline Overview

The pipeline runs in eight stages:

| Stage | Agent | Role |
|-------|-------|------|
| 1 | **Muse** | Generates thematic concepts from the prompt |
| 2 | **Gardener** | Sows concrete seeds from the concepts |
| 3 | **Poet** | Writes the initial draft |
| 4–6 | **Psychologist → Architect → Editor → Sentinel → Poet** | Four refinement cycles (not / one / two / three): psychological analysis, structural review, editorial notes, forbidden-word screening, then revision |
| 7 | **Evaluator** | Compares poem versions and scores the trajectory |
| 8 | **Critic / Publisher** *(optional)* | Critical review and publication to `publications/` |

Each refinement cycle follows the same sub-pipeline:

```
Psychologist → Architect → Editor → Sentinel → Poet (revise) → Evaluator
```

---

## Architecture

### Structured outputs

All agent outputs are Pydantic models defined in [`utilities/models.py`](src/crewai_poetry_crew/utilities/models.py). Tasks declare `output_pydantic=<Model>` so CrewAI validates the response at the framework level. There is no text-embedded JSON or manual parsing.

Key models: `MuseModel`, `GardenerModel`, `PoetModel`, `PsychologistModel`, `ArchitectModel`, `EditorModel`, `SentinelModel`, `EvaluatorModel`, `CriticModel`, `PublisherModel`.

### Validation guardrails

[`utilities/validation_guardrails.py`](src/crewai_poetry_crew/utilities/validation_guardrails.py) wraps each task output with a typed guardrail (max 3 retries). If validation fails after all retries the pipeline raises rather than passing a malformed payload downstream.

### Flow state

[`flow_state.py`](src/crewai_poetry_crew/flow_state.py) defines `PoemFlowState` — the single authoritative source of truth during execution. It stores the complete Pydantic model for every stage output, keyed by iteration where appropriate:

```python
state.muse_output          # MuseModel
state.poet_outputs         # Dict[str, PoetModel]  keyed by 'initial'/'not'/'one'/'two'/'three'/'finalise'
state.psychologist_outputs # Dict[str, PsychologistModel]  keyed by iteration
state.evaluator_outputs    # List[EvaluatorModel]
state.current_poem         # Poem  (convenience accessor to latest poet output)
```

### Orchestration

[`poem_flow.py`](src/crewai_poetry_crew/poem_flow.py) implements `PoemFlowOrchestrator`, which wraps the crew and drives each stage in order. It captures every task output into `PoemFlowState` and delegates persistence to the crew's callback.

### Observability

[`utilities/poem_event_listener.py`](src/crewai_poetry_crew/utilities/poem_event_listener.py) extends CrewAI's `BaseEventListener` and registers handlers on the global event bus. Task start, completion (with a model-specific summary), failure, and crew lifecycle events are all logged via the framework — no bespoke aggregation. The listener is purely observational and does not mutate state.

---

## Setup

Requires Python 3.10–3.13.

```bash
pip install uv
uv sync
```

Copy `.env.example` to `.env` and set your API key:

```
GOOGLE_API_KEY=...   # used by default (Gemini 2.0 Flash Lite)
```

The LLM is configured in [`crew.py`](src/crewai_poetry_crew/crew.py). Swap the `llm = LLM(...)` line to use a different provider.

---

## Running

```bash
crewai run
```

Or directly:

```bash
python -m crewai_poetry_crew.main
```

To use Flow-based orchestration (default is Crew-based):

```bash
USE_FLOW=true crewai run
```

Outputs:
- `logs/crewai-<timestamp>.log` — execution log
- `logs/crewai-<timestamp>.json` — all validated model outputs in order
- `logs/crewai-<timestamp>.out` — redirected stdout/stderr
- `publications/<title>-<timestamp>.md` — the finished poem (if Publisher runs)

---

## Configuration

### Persona

The pipeline is configured around a poet persona. Personas are loaded from the `descriptions/` directory via [`utilities/read_personas.py`](src/crewai_poetry_crew/utilities/read_personas.py). The active persona is set in `main.py`:

```python
persona = get_persona(name="Richard-Siken")
```

Each persona injects poet-specific instructions into the Poet, Psychologist, Architect, and Editor agent prompts, shaping the style and critical lens applied throughout the pipeline.

### Prompt

The seed prompt is set in `main.py`:

```python
PROMPT = "Your name is a knot I can't untie in my chest."
```

This line is passed to the Muse as the starting point for concept generation.

### Pipeline flags

In [`crew.py`](src/crewai_poetry_crew/crew.py):

```python
EVALUATE = True                   # include Evaluator tasks
INCLUDE_CRITIC_AND_PUBLISHER = False  # include Critic and Publisher
```

---

## Prompt Reference: The Unopened Message

The default prompt concept used in this pipeline's experiments:

> Write a poem addressed to a message you will never send, and to the person who will never receive it.

The message might be a text typed and deleted, a letter written and burned, an email saved in drafts for years, words whispered to a photograph, a confession spoken to an empty chair.

Guiding questions for the Muse:
- **The Medium** — where does this unsent message live, and how does its physical or digital nature influence tone?
- **The Content** — what is the one true thing the message needs to say?
- **The Silence** — why can't it be sent? The power of the poem lives here.
- **The Body** — where is the weight of this unsent message felt physically?
- **A Metaphor** — compare the message to an object.

Seed lines used in experiments:

> "Your name is a knot I can't untie in my chest."
>
> "I have composed the message to you on the inside of my eyelids."
>
> "The draft folder is a museum of my courage, and every exhibit is closed."

---

## Project Structure

```
src/crewai_poetry_crew/
├── main.py                        # Entry point; USE_FLOW flag
├── crew.py                        # CrewAIPoetryCrew; task callbacks; guardrails
├── poem_flow.py                   # PoemFlowOrchestrator
├── flow_state.py                  # PoemFlowState (authoritative state)
├── agents/                        # One file per agent
├── tasks/                         # One file per task (output_pydantic set here)
├── tools/                         # Custom tools
└── utilities/
    ├── models.py                  # All Pydantic models
    ├── validation_guardrails.py   # Typed guardrails with retry logic
    ├── poem_event_listener.py     # CrewAI-native observability
    ├── read_personas.py           # Persona loader
    └── ...

evaluation/                        # Offline metrics and snapshot analysis
publications/                      # Finished poems (Markdown)
logs/                              # Runtime logs and model output JSON
descriptions/                      # Saved agent/task descriptions per persona
```
