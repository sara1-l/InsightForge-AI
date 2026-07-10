import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent.memory import AgentMemory
from app.agent.orchestrator import agent_orchestrator
from app.agent.types import AgentStatus, StepStatus
from app.core.exceptions import bad_request, not_found
from app.models.research_agent import AgentSession, AgentStep
from app.models.user import User
from app.models.workspace import ActivityType
from app.schemas.research_agent import (
    AgentPlanStepRead,
    AgentSessionDetailRead,
    AgentSessionListItem,
    AgentSessionListResponse,
    AgentSessionRead,
    AgentStepDetailRead,
    StartAgentRequest,
)
from app.services.project_service import project_service
from app.services.workspace_service import workspace_service

logger = logging.getLogger(__name__)


class AgentService:
    def start_run(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        payload: StartAgentRequest,
    ) -> AgentSessionDetailRead:
        project_service.get_project(db, user, project_id)

        memory = AgentMemory()
        if payload.document_ids:
            memory.set_documents(payload.document_ids)

        session = AgentSession(
            user_id=user.id,
            project_id=project_id,
            goal=payload.goal.strip(),
            research_mode=payload.research_mode,
            status=AgentStatus.planning,
            memory=memory.data,
            document_ids=[str(doc_id) for doc_id in payload.document_ids] if payload.document_ids else None,
        )
        db.add(session)
        db.commit()
        db.refresh(session)

        try:
            plan = agent_orchestrator.create_plan(
                db, user, project_id, payload.goal, payload.research_mode, memory
            )

            plan_records: list[dict] = []
            for step in plan.steps:
                agent_step = AgentStep(
                    session_id=session.id,
                    step_number=step.step_number,
                    title=step.title,
                    tool_name=step.tool_name,
                    status=StepStatus.pending,
                    input_data={"description": step.description},
                    progress_message=step.description[:255] if step.description else step.title,
                )
                db.add(agent_step)
                db.flush()
                plan_records.append(
                    {
                        "step_id": str(agent_step.id),
                        "step_number": step.step_number,
                        "title": step.title,
                        "tool_name": step.tool_name,
                        "description": step.description,
                        "rationale": step.rationale,
                    }
                )

            session.plan = plan_records
            session.status = AgentStatus.executing
            db.commit()

            workspace_service.log_activity(
                db,
                user,
                ActivityType.agent_run_started,
                f"Agent started: {payload.goal[:80]}",
                project_id=project_id,
                metadata={"session_id": str(session.id)},
            )
            db.commit()

            agent_orchestrator.execute_session(db, session, user)

            workspace_service.log_activity(
                db,
                user,
                ActivityType.agent_run_completed,
                f"Agent completed: {payload.goal[:80]}",
                project_id=project_id,
                metadata={"session_id": str(session.id)},
            )
            db.commit()
            db.refresh(session)
            return self._to_detail(db, session)
        except Exception as exc:
            logger.exception("Agent run failed")
            session.status = AgentStatus.failed
            session.error_message = str(exc)[:500]
            db.commit()
            raise bad_request(f"Agent run failed: {exc}") from exc

    def get_session(self, db: Session, user: User, session_id: UUID) -> AgentSessionDetailRead:
        session = self._get_session(db, user, session_id)
        return self._to_detail(db, session)

    def list_sessions(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ) -> AgentSessionListResponse:
        project_service.get_project(db, user, project_id)
        items = db.scalars(
            select(AgentSession)
            .where(AgentSession.project_id == project_id, AgentSession.user_id == user.id)
            .order_by(AgentSession.created_at.desc())
        ).all()
        return AgentSessionListResponse(
            items=[
                AgentSessionListItem(
                    id=item.id,
                    project_id=item.project_id,
                    goal=item.goal,
                    research_mode=item.research_mode,
                    status=item.status,
                    created_at=item.created_at,
                    updated_at=item.updated_at,
                )
                for item in items
            ],
            total=len(items),
        )

    def clear_memory(self, db: Session, user: User, session_id: UUID) -> AgentSessionRead:
        session = self._get_session(db, user, session_id)
        memory = AgentMemory()
        session.memory = memory.data
        db.commit()
        db.refresh(session)
        return self._to_read(session)

    def _get_session(self, db: Session, user: User, session_id: UUID) -> AgentSession:
        session = db.get(AgentSession, session_id)
        if session is None or session.user_id != user.id:
            raise not_found("Agent session")
        return session

    def _to_read(
        self,
        session: AgentSession,
        steps: list[AgentStep] | None = None,
    ) -> AgentSessionRead:
        plan = self._plan_steps(session, steps)
        return AgentSessionRead(
            id=session.id,
            project_id=session.project_id,
            goal=session.goal,
            research_mode=session.research_mode,
            status=session.status,
            plan=plan,
            memory=session.memory or {},
            document_ids=[UUID(doc_id) for doc_id in session.document_ids] if session.document_ids else None,
            final_output=session.final_output,
            tools_used=session.tools_used or [],
            documents_used=session.documents_used or [],
            error_message=session.error_message,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )

    def _to_detail(self, db: Session, session: AgentSession) -> AgentSessionDetailRead:
        steps = db.scalars(
            select(AgentStep)
            .where(AgentStep.session_id == session.id)
            .order_by(AgentStep.step_number)
        ).all()
        base = self._to_read(session, steps)
        return AgentSessionDetailRead(
            **base.model_dump(),
            steps=[
                AgentStepDetailRead(
                    step_id=step.id,
                    step_number=step.step_number,
                    title=step.title,
                    tool_name=step.tool_name,
                    status=step.status,
                    progress_message=step.progress_message,
                    documents_used=step.documents_used or [],
                    artifact_type=step.artifact_type,
                    artifact_id=step.artifact_id,
                    output_data=step.output_data,
                )
                for step in steps
            ],
        )

    def _plan_steps(
        self,
        session: AgentSession,
        steps: list[AgentStep] | None = None,
    ) -> list[AgentPlanStepRead]:
        if not session.plan:
            return []
        step_items = steps if steps is not None else list(session.steps or [])
        step_status_map = {str(s.id): s for s in step_items} if step_items else {}
        result: list[AgentPlanStepRead] = []
        for item in session.plan:
            step_id = UUID(item["step_id"])
            db_step = step_status_map.get(item["step_id"])
            result.append(
                AgentPlanStepRead(
                    step_id=step_id,
                    step_number=item["step_number"],
                    title=item["title"],
                    tool_name=item["tool_name"],
                    description=item.get("description"),
                    rationale=item.get("rationale"),
                    status=db_step.status if db_step else StepStatus.pending,
                    progress_message=db_step.progress_message if db_step else None,
                    documents_used=db_step.documents_used or [] if db_step else [],
                    artifact_type=db_step.artifact_type if db_step else None,
                    artifact_id=db_step.artifact_id if db_step else None,
                )
            )
        return result


agent_service = AgentService()
