import logging
import time
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.agent.llm_schemas import AgentFinalOutputLLM, AgentPlanLLM
from app.agent.memory import AgentMemory
from app.agent.prompts import (
    FINAL_SYNTHESIS_SYSTEM_PROMPT,
    PLANNING_SYSTEM_PROMPT,
    build_planning_user_prompt,
    build_synthesis_user_prompt,
    build_tool_catalog,
)
from app.agent.registry import AgentContext, tool_registry
from app.agent.tools import register_all_tools
from app.agent.types import MODE_DEFAULT_TOOLS, AgentStatus, ResearchMode, StepStatus, ToolName
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.research_agent import AgentSession, AgentStep
from app.models.user import User
from app.services.project_service import project_service

logger = logging.getLogger(__name__)

register_all_tools(tool_registry)


def _json_safe(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)
    if isinstance(value, dict):
        return {str(key): _json_safe(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_json_safe(item) for item in value]
    return value


class AgentOrchestrator:
    def create_plan(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        goal: str,
        research_mode: ResearchMode,
        memory: AgentMemory,
    ) -> AgentPlanLLM:
        project = project_service.get_project(db, user, project_id)
        project_context = f"Project: {project.name}. {project.description or ''}"

        try:
            plan = llm_service.generate_structured_response(
                PLANNING_SYSTEM_PROMPT,
                build_planning_user_prompt(
                    goal,
                    research_mode,
                    build_tool_catalog(),
                    project_context,
                    memory.summary(),
                ),
                AgentPlanLLM,
            )
        except LLMProviderError:
            plan = self._fallback_plan(goal, research_mode)

        plan = self._validate_plan(plan, research_mode)
        return plan

    def execute_session(
        self,
        db: Session,
        session: AgentSession,
        user: User,
    ) -> AgentSession:
        memory = AgentMemory(session.memory or {})
        memory.add_question(session.goal)

        doc_ids = None
        if session.document_ids:
            doc_ids = [UUID(doc_id) for doc_id in session.document_ids]

        context = AgentContext(
            db=db,
            user=user,
            project_id=session.project_id,
            session_id=session.id,
            goal=session.goal,
            research_mode=session.research_mode,
            memory=memory,
            document_ids=doc_ids,
        )

        session.status = AgentStatus.executing
        db.commit()

        plan_steps = session.plan or []
        all_documents: list[str] = []
        tools_used: list[str] = []

        for step_data in plan_steps:
            step = db.get(AgentStep, UUID(step_data["step_id"]))
            if step is None:
                continue

            step.status = StepStatus.running
            step.progress_message = f"Running {step.tool_name}..."
            db.commit()

            try:
                tool_name = step.tool_name
                step_started = time.perf_counter()
                result = tool_registry.execute(tool_name, context, step.input_data or {})
                duration_ms = round((time.perf_counter() - step_started) * 1000, 2)
                step.status = StepStatus.completed if result.success else StepStatus.failed
                step.output_data = {
                    "summary": result.summary,
                    "data": _json_safe(result.data),
                    "success": result.success,
                    "duration_ms": duration_ms,
                }
                step.documents_used = result.documents_used
                step.progress_message = result.progress_message or step.title
                step.artifact_type = result.artifact_type
                step.artifact_id = result.artifact_id

                memory.add_tool_used(tool_name)
                tools_used.append(tool_name)
                all_documents.extend(result.documents_used)

                context.step_outputs.append(
                    {
                        "step": step.title,
                        "tool": tool_name,
                        "summary": result.summary,
                        "documents": result.documents_used,
                    }
                )
                if result.summary:
                    memory.add_finding(result.summary[:200])
            except Exception as exc:
                logger.exception("Agent step failed: %s", step.tool_name)
                step.status = StepStatus.failed
                step.output_data = {"error": str(exc)}
                step.progress_message = f"Failed: {exc}"

            db.commit()

        final_output = self._build_final_output(session.goal, plan_steps, context, all_documents, tools_used)
        session.final_output = final_output
        session.memory = memory.data
        session.status = AgentStatus.completed
        session.tools_used = tools_used
        session.documents_used = list(dict.fromkeys(all_documents))
        db.commit()
        db.refresh(session)
        return session

    def _build_final_output(
        self,
        goal: str,
        plan_steps: list[dict[str, Any]],
        context: AgentContext,
        documents: list[str],
        tools_used: list[str],
    ) -> dict[str, Any]:
        plan_summary = "\n".join(
            f"{s.get('step_number')}. {s.get('title')} ({s.get('tool_name')})" for s in plan_steps
        )
        step_outputs = "\n\n".join(
            f"[{o['tool']}] {o['step']}\n{o['summary']}" for o in context.step_outputs
        )

        try:
            result = llm_service.generate_structured_response(
                FINAL_SYNTHESIS_SYSTEM_PROMPT,
                build_synthesis_user_prompt(goal, plan_summary, step_outputs, documents),
                AgentFinalOutputLLM,
            )
            return {
                **result.model_dump(),
                "tools_used": tools_used,
                "plan": plan_steps,
            }
        except LLMProviderError:
            return {
                "summary": context.step_outputs[-1]["summary"] if context.step_outputs else "Research completed.",
                "key_findings": [o["summary"][:200] for o in context.step_outputs[:5]],
                "retrieved_facts": [],
                "ai_interpretation": [],
                "suggestions": [],
                "documents_referenced": documents,
                "tools_used_summary": tools_used,
                "confidence": "medium",
                "tools_used": tools_used,
                "plan": plan_steps,
            }

    def _validate_plan(self, plan: AgentPlanLLM, mode: ResearchMode) -> AgentPlanLLM:
        valid_tools = {t.value for t in ToolName}
        cleaned = []
        for step in plan.steps:
            if step.tool_name not in valid_tools:
                continue
            cleaned.append(step)

        if not cleaned:
            cleaned = self._fallback_plan_steps(mode)

        plan.steps = cleaned
        return plan

    def _fallback_plan(self, goal: str, mode: ResearchMode) -> AgentPlanLLM:
        steps = self._fallback_plan_steps(mode)
        return AgentPlanLLM(
            goal_summary=goal,
            steps=steps,
            expected_outputs=["Evidence summary", "Research findings", "Recommendations"],
        )

    def _fallback_plan_steps(self, mode: ResearchMode):
        from app.agent.llm_schemas import PlanStepLLM

        tools = MODE_DEFAULT_TOOLS.get(mode, MODE_DEFAULT_TOOLS[ResearchMode.deep_research])
        return [
            PlanStepLLM(
                step_number=i + 1,
                title=tool.value.replace("_", " ").title(),
                tool_name=tool.value,
                description=f"Execute {tool.value}",
                rationale="Default plan for research mode",
            )
            for i, tool in enumerate(tools)
        ]


agent_orchestrator = AgentOrchestrator()
