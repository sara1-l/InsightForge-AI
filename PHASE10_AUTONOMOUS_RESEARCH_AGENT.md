# Phase 10 — Autonomous AI Research Agent

Phase 10 turns InsightForge AI from a document assistant into an **autonomous research workflow agent** that can:

- accept a high-level goal,
- build a visible execution plan,
- choose and run modular tools,
- preserve session memory,
- track progress across multiple steps,
- and produce structured final outputs without exposing hidden reasoning.

## Architecture

```text
User Goal
   │
   ▼
Agent Service
   │
   ▼
Agent Orchestrator
   ├─ Planning prompt → AgentPlanLLM
   ├─ Tool registry lookup
   ├─ Step execution loop
   ├─ Memory updates
   └─ Final synthesis → AgentFinalOutputLLM
   │
   ▼
Persisted Agent Session + Steps
   │
   ▼
Frontend Timeline / Outputs / History
```

## Core design decisions

| Decision | Why |
|----------|-----|
| Add a dedicated `agent/` domain package | Keeps orchestration isolated and modular rather than embedding logic in chat or reports |
| Use a tool registry | New tools can be added without changing orchestrator flow |
| Reuse existing services | Discovery, retrieval, intelligence, reports, and workspace already encode core business logic |
| Persist plan + step outputs | Makes the agent inspectable, resumable in spirit, and auditable |
| Structured planning/final output schemas | Keeps planning deterministic and avoids free-form hidden reasoning |
| Expose plan/progress/tools/docs only | Meets the “no chain-of-thought” requirement |

## Backend modules

### New package

`backend/app/agent/`

- `types.py` — research modes, statuses, tool names
- `llm_schemas.py` — plan and final synthesis structured schemas
- `prompts.py` — planning and final synthesis prompts
- `memory.py` — persisted session memory helper
- `registry.py` — modular tool registry
- `tools.py` — wrappers over existing platform capabilities
- `orchestrator.py` — planning, execution, final synthesis

### New models

`backend/app/models/research_agent.py`

- `AgentSession`
- `AgentStep`

### New migration

`backend/alembic/versions/011_research_agent.py`

Creates:

- `agent_sessions`
- `agent_steps`

Adds activity types:

- `agent_run_started`
- `agent_run_completed`

## Tool registry

Current registered tools:

- `discovery_search`
- `semantic_search`
- `document_retrieval`
- `rag_answer`
- `knowledge_base`
- `compare_documents`
- `analyze_gaps`
- `generate_synthesis`
- `generate_recommendations`
- `generate_report`
- `create_note`

Each tool returns a normalized `ToolResult`:

- success
- summary
- structured data
- documents used
- progress message
- optional artifact type/id

This means future tools can be added by:

1. implementing a handler,
2. returning `ToolResult`,
3. registering it in `register_all_tools()`.

No orchestrator rewrite is needed.

## Planning strategy

The orchestrator first asks the LLM for an `AgentPlanLLM`.

The planning prompt includes:

- the research goal,
- current mode,
- project context,
- session memory summary,
- available tools.

The plan is then validated:

- only registered `tool_name` values are accepted,
- invalid tools are dropped,
- if the plan becomes empty, a mode-based fallback plan is generated.

This guarantees the agent always executes only known tools.

## Memory system

Memory is stored on `agent_sessions.memory` as JSONB.

Tracked state:

- previous questions
- selected document IDs
- recent findings
- tools used
- preferences

Supported action:

- clear memory via API

This gives lightweight conversational continuity without mixing it into hidden reasoning.

## Tool-calling flow

```text
Goal
  ↓
Plan creation
  ↓
Persist plan steps
  ↓
For each step:
  - mark running
  - execute tool
  - store output
  - update memory
  - collect documents used
  ↓
Final synthesis
  ↓
Persist final output
```

## Reused platform capabilities

| Capability | Reused service |
|-----------|----------------|
| Discovery | `discovery_service` |
| Retrieval / semantic search | `retrieval_service` |
| Knowledge base | `project_knowledge_base` |
| RAG answer | retrieval + chat prompt utilities + `llm_service` |
| Compare | `project_intelligence_engine.compare_documents` |
| Gaps | `project_intelligence_engine.analyze_gaps` |
| Synthesis | `project_intelligence_engine.synthesize` |
| Recommendations | `project_intelligence_engine.generate_recommendations` |
| Reports | `report_service.generate_report` |
| Notes | `workspace_service.create_note` |

## Safety model

Implemented safeguards:

- no hidden chain-of-thought output
- only registered tools can execute
- RAG answer refuses weak-evidence responses using existing confidence logic
- reports still validate citations against in-scope documents
- final output explicitly separates:
  - retrieved facts
  - AI interpretation
  - suggestions

## API endpoints

| Method | Path | Purpose |
|--------|------|---------|
| POST | `/api/v1/projects/{project_id}/agent/runs` | Start a new agent run |
| GET | `/api/v1/projects/{project_id}/agent/runs` | List project agent runs |
| GET | `/api/v1/agent/runs/{session_id}` | Get session detail with steps |
| POST | `/api/v1/agent/runs/{session_id}/clear-memory` | Clear session memory |

## Frontend

New route:

- `/projects/:id/agent`

Page:

- `frontend/src/features/agent/pages/ResearchAgentPage.tsx`

Features:

- goal input
- research mode selector
- optional document scope
- visible plan
- step timeline
- tool outputs
- final structured output
- save note
- bookmark run
- history sidebar
- clear memory

Project navigation now includes:

- **AI Research Agent**

## Database schema

### `agent_sessions`

- project/user ownership
- goal
- mode
- status
- plan JSON
- memory JSON
- document IDs
- final output JSON
- tools used
- documents used
- error message

### `agent_steps`

- session link
- step number
- title
- tool name
- status
- input/output JSON
- documents used
- progress message
- artifact metadata

## Testing

Added:

- `backend/tests/test_agent.py`

Covered scenarios:

1. create run from high-level goal
2. generate plan
3. execute multiple steps
4. persist final output
5. list and fetch run history
6. clear memory

## Validation commands

```powershell
cd backend
.venv\Scripts\python -m alembic upgrade head
.venv\Scripts\python -m pytest tests/test_agent.py tests/test_reports.py -v

cd ../frontend
npm run build
```

## Current limitations

- execution is synchronous within the request lifecycle
- tool selection is plan-driven; per-step LLM reselection can be added later
- no cancellation/resume endpoint yet
- no background worker queue yet for very long jobs
- discovery results are analyzed but not auto-imported into the project

## Recommended future improvements

1. background task execution with polling
2. per-step adaptive replanning
3. auto-import selected discovery papers
4. richer artifact rendering for comparison tables and reports
5. resume / cancel / retry failed step support
6. export final agent output to PDF/DOCX/Markdown
