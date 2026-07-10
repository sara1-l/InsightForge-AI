import logging
import time
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.chat.confidence import (
    build_citations,
    compute_confidence,
    confidence_disclaimer,
    should_refuse_answer,
)
from app.chat.prompts import EVIDENCE_NOT_FOUND, build_system_prompt, build_user_prompt
from app.core.config import settings
from app.core.exceptions import bad_request, not_found
from app.llm.errors import LLMProviderError
from app.llm.service import llm_service
from app.models.chat import ChatAction, ChatMessage, ChatScope, ChatSession, ConfidenceLevel
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.models.workspace import ActivityType
from app.retrieval.ranking import enrich_result
from app.services.project_service import project_service
from app.services.retrieval_service import retrieval_service
from app.services.trace_service import trace_service
from app.services.workspace_service import workspace_service

logger = logging.getLogger(__name__)


class ChatService:
    def chat(
        self,
        db: Session,
        user: User,
        message: str,
        project_id: UUID,
        document_id: UUID | None = None,
        session_id: UUID | None = None,
        action: ChatAction = ChatAction.chat,
    ) -> dict:
        started = time.perf_counter()
        project_service.get_project(db, user, project_id)
        scope = ChatScope.document if document_id else ChatScope.project

        if document_id is not None:
            document = db.scalar(
                select(Document).where(
                    Document.id == document_id,
                    Document.project_id == project_id,
                    Document.user_id == user.id,
                )
            )
            if document is None:
                raise not_found("Document")
            if document.status != DocumentStatus.completed:
                raise bad_request("Document must be fully processed before chatting")

        session = self._get_or_create_session(
            db, user, project_id, document_id, scope, session_id, message
        )

        user_message = ChatMessage(
            session_id=session.id,
            role="user",
            content=message.strip(),
            action=action,
        )
        db.add(user_message)
        db.flush()

        retrieval_started = time.perf_counter()
        retrieval_query = self._retrieval_query(message, action)
        top_k = settings.chat_retrieval_top_k

        if document_id is None:
            chunks = retrieval_service.semantic_search_diverse(
                db,
                user,
                retrieval_query,
                project_id=project_id,
                per_document_k=settings.project_intelligence_per_doc_k,
            )
        else:
            chunks = retrieval_service.semantic_search(
                db,
                user,
                retrieval_query,
                project_id=project_id,
                document_id=document_id,
                top_k=top_k,
            )

        chunks = [
            enrich_result(chunk, retrieval_query, rank)
            for rank, chunk in enumerate(chunks, start=1)
        ]
        retrieval_ms = round((time.perf_counter() - retrieval_started) * 1000, 2)

        confidence_str, show_warning = compute_confidence(chunks)
        confidence = ConfidenceLevel(confidence_str)
        citations = build_citations(chunks)
        low_confidence = show_warning
        llm_response = None
        active_llm_config = llm_service.get_active_config()
        prompt_action = self._prompt_action(action, message)
        system_prompt = None
        user_prompt = None
        refused = should_refuse_answer(chunks)

        if refused:
            answer = EVIDENCE_NOT_FOUND
            low_confidence = True
            confidence = ConfidenceLevel.low
            llm_ms = 0.0
        else:
            history = self._recent_history(db, session.id)
            system_prompt = build_system_prompt(prompt_action)
            user_prompt = build_user_prompt(message, chunks, history)

            llm_started = time.perf_counter()
            try:
                llm_response = llm_service.generate_response_with_metadata(
                    system_prompt, user_prompt
                )
                answer = llm_response.content
            except LLMProviderError as exc:
                logger.warning("LLM generation failed: %s", exc.user_message)
                raise bad_request(exc.user_message) from exc
            llm_ms = round((time.perf_counter() - llm_started) * 1000, 2)

            if self._is_llm_refusal(answer) and chunks:
                logger.info("LLM refused despite retrieved chunks; retrying with stronger instruction")
                retry_prompt = (
                    f"{user_prompt}\n\n"
                    "IMPORTANT: The retrieved context above IS relevant. "
                    "Answer using it. Do not refuse."
                )
                try:
                    retry_started = time.perf_counter()
                    retry_response = llm_service.generate_response_with_metadata(
                        system_prompt, retry_prompt
                    )
                    llm_response = retry_response
                    answer = retry_response.content
                    llm_ms += round((time.perf_counter() - retry_started) * 1000, 2)
                except LLMProviderError:
                    pass

            if self._is_llm_refusal(answer) and not should_refuse_answer(chunks):
                disclaimer = confidence_disclaimer(confidence_str)
                if disclaimer and disclaimer not in answer:
                    answer = answer + disclaimer
            elif not self._is_llm_refusal(answer):
                disclaimer = confidence_disclaimer(confidence_str)
                if disclaimer and disclaimer not in answer:
                    answer = answer + disclaimer

            if self._is_llm_refusal(answer):
                low_confidence = True
                confidence = ConfidenceLevel.low

        total_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            "Chat completed project=%s chunks=%d confidence=%s retrieval_ms=%.1f llm_ms=%.1f",
            project_id,
            len(chunks),
            confidence_str,
            retrieval_ms,
            llm_ms,
        )

        debug_metadata = self._build_debug_metadata(
            message=message.strip(),
            action=action,
            prompt_action=prompt_action,
            retrieval_query=retrieval_query,
            chunks=chunks,
            citations=citations,
            retrieval_ms=retrieval_ms,
            llm_ms=llm_ms,
            total_ms=total_ms,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            refused=refused,
            trace_started=started,
        )

        assistant_message = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
            action=action,
            confidence=confidence,
            low_confidence=low_confidence,
            citations=citations,
        )
        db.add(assistant_message)
        db.flush()
        trace_service.create_chat_trace(
            db,
            user_id=user.id,
            project_id=project_id,
            document_id=document_id,
            chat_session_id=session.id,
            chat_message_id=assistant_message.id,
            question=message.strip(),
            final_answer=answer,
            retrieval_chunks=chunks,
            citations=citations,
            llm_response=llm_response,
            llm_provider=active_llm_config.get("provider"),
            llm_model=active_llm_config.get("model"),
            retrieval_ms=retrieval_ms,
            llm_ms=llm_ms,
            total_ms=total_ms,
            debug_metadata=debug_metadata,
        )
        workspace_service.log_activity(
            db,
            user,
            ActivityType.question_asked,
            f"Asked question in {scope.value} chat",
            project_id=project_id,
            document_id=document_id,
            description=message[:255],
        )
        db.commit()
        db.refresh(assistant_message)

        return {
            "session_id": session.id,
            "message": self._serialize_message(assistant_message),
            "user_message_id": user_message.id,
            "debug": {
                "retrieval_ms": retrieval_ms,
                "llm_ms": llm_ms,
                "total_ms": total_ms,
                "chunks_retrieved": len(chunks),
                "retrieval_query": retrieval_query,
            },
        }

    def get_history(self, db: Session, user: User, session_id: UUID) -> dict:
        session = db.scalar(
            select(ChatSession).where(
                ChatSession.id == session_id,
                ChatSession.user_id == user.id,
            )
        )
        if session is None:
            raise not_found("Chat session")

        messages = db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at)
        ).all()

        return {
            "session_id": session.id,
            "project_id": session.project_id,
            "document_id": session.document_id,
            "scope": session.scope.value,
            "title": session.title,
            "messages": [self._serialize_message(message) for message in messages],
        }

    def list_sessions(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID | None = None,
    ) -> list[dict]:
        project_service.get_project(db, user, project_id)
        stmt = select(ChatSession).where(
            ChatSession.user_id == user.id,
            ChatSession.project_id == project_id,
        )
        if document_id is not None:
            stmt = stmt.where(ChatSession.document_id == document_id)
        sessions = db.scalars(stmt.order_by(ChatSession.updated_at.desc())).all()
        return [
            {
                "session_id": session.id,
                "title": session.title,
                "scope": session.scope.value,
                "document_id": session.document_id,
                "updated_at": session.updated_at,
            }
            for session in sessions
        ]

    def _get_or_create_session(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID | None,
        scope: ChatScope,
        session_id: UUID | None,
        message: str,
    ) -> ChatSession:
        if session_id is not None:
            session = db.scalar(
                select(ChatSession).where(
                    ChatSession.id == session_id,
                    ChatSession.user_id == user.id,
                    ChatSession.project_id == project_id,
                )
            )
            if session is None:
                raise not_found("Chat session")
            if document_id and session.document_id != document_id:
                raise bad_request("Session scope does not match document")
            return session

        title = message.strip()[:80] or "Research Chat"
        session = ChatSession(
            user_id=user.id,
            project_id=project_id,
            document_id=document_id,
            scope=scope,
            title=title,
        )
        db.add(session)
        db.flush()
        return session

    def _recent_history(self, db: Session, session_id: UUID) -> list[dict]:
        messages = db.scalars(
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.created_at.desc())
            .limit(6)
        ).all()
        return [{"role": message.role, "content": message.content} for message in reversed(messages)]

    def _retrieval_query(self, message: str, action: ChatAction) -> str:
        action_queries = {
            ChatAction.explain_document: "overview main concepts introduction summary",
            ChatAction.summarize_document: "summary abstract overview key points conclusions",
            ChatAction.key_findings: "key findings results conclusions outcomes",
            ChatAction.important_numbers: "numbers statistics metrics data values percentages",
            ChatAction.generate_notes: "definitions concepts topics important details",
            ChatAction.generate_mcqs: "facts concepts definitions key information",
            ChatAction.generate_interview_questions: "methodology findings concepts technical details",
        }
        if action == ChatAction.chat:
            return message
        return f"{message} {action_queries.get(action, '')}".strip()

    def _prompt_action(self, action: ChatAction, message: str) -> str:
        if action != ChatAction.chat:
            return action.value
        lower = message.lower()
        intent_map = [
            ("explain_beginner", ("beginner", "simple terms", "eli5", "like i'm")),
            ("compare_findings", ("compare", "difference", "versus", " vs ")),
            ("methodology", ("methodology", "methods", "approach", "how was")),
            ("limitations", ("limitation", "weakness", "constraint")),
            ("future_work", ("future work", "next steps", "future research")),
            ("technologies_used", ("technolog", "tools", "framework", "stack")),
            ("key_findings", ("key finding", "main finding", "findings")),
            ("summarize_document", ("summarize", "summary", "overview")),
        ]
        for intent, keywords in intent_map:
            if any(keyword in lower for keyword in keywords):
                return intent
        return "chat"

    def _is_llm_refusal(self, answer: str) -> bool:
        lower = answer.lower()
        return (
            "cannot find" in lower
            or "could not find" in lower
            or "no relevant information" in lower
            or "insufficient evidence" in lower
        )

    def _serialize_message(self, message: ChatMessage) -> dict:
        return {
            "id": message.id,
            "role": message.role,
            "content": message.content,
            "action": message.action.value,
            "confidence": message.confidence.value if message.confidence else None,
            "low_confidence": message.low_confidence,
            "citations": message.citations,
            "created_at": message.created_at,
        }

    def _build_debug_metadata(
        self,
        *,
        message: str,
        action: ChatAction,
        prompt_action: str,
        retrieval_query: str,
        chunks: list[dict],
        citations: list[dict],
        retrieval_ms: float,
        llm_ms: float,
        total_ms: float,
        system_prompt: str | None,
        user_prompt: str | None,
        refused: bool,
        trace_started: float,
    ) -> dict:
        now = datetime.now(UTC)
        citation_ms = max(total_ms - retrieval_ms - llm_ms, 0.0)
        doc_ids = {str(chunk.get("document_id")) for chunk in chunks if chunk.get("document_id")}
        context_chars = sum(len(chunk.get("chunk_text", "")) for chunk in chunks)
        estimated_tokens = round(context_chars / 4) if context_chars else 0

        pipeline = [
            {"stage": "user_question", "label": "User Question", "status": "completed", "duration_ms": 0.0},
            {
                "stage": "intent_detection",
                "label": "Intent Detection",
                "status": "completed",
                "duration_ms": 0.0,
                "metadata": {"intent": prompt_action, "action": action.value},
            },
            {
                "stage": "semantic_search",
                "label": "Semantic Search",
                "status": "completed",
                "duration_ms": retrieval_ms,
                "metadata": {"query": retrieval_query},
            },
            {
                "stage": "vector_retrieval",
                "label": "Vector Retrieval",
                "status": "completed",
                "duration_ms": retrieval_ms,
                "metadata": {"chunks_returned": len(chunks)},
            },
            {
                "stage": "retrieved_chunks",
                "label": "Retrieved Chunks",
                "status": "completed",
                "metadata": {"count": len(chunks), "documents": len(doc_ids)},
            },
            {
                "stage": "prompt_construction",
                "label": "Prompt Construction",
                "status": "completed",
                "duration_ms": 0.0,
            },
            {
                "stage": "llm_request",
                "label": "LLM Request",
                "status": "skipped" if refused else "completed",
                "duration_ms": llm_ms if not refused else 0.0,
            },
            {
                "stage": "llm_response",
                "label": "LLM Response",
                "status": "skipped" if refused else "completed",
            },
            {
                "stage": "citation_generation",
                "label": "Citation Generation",
                "status": "completed",
                "duration_ms": citation_ms,
                "metadata": {"citations": len(citations)},
            },
            {"stage": "final_answer", "label": "Final Answer", "status": "completed"},
        ]

        timeline = [
            {"timestamp": now.isoformat(), "label": "User question received", "stage": "user_question"},
            {
                "timestamp": now.isoformat(),
                "label": "Retrieval finished",
                "stage": "vector_retrieval",
                "metadata": {"duration_ms": retrieval_ms},
            },
            {
                "timestamp": now.isoformat(),
                "label": "Prompt built",
                "stage": "prompt_construction",
            },
            {
                "timestamp": now.isoformat(),
                "label": "LLM response received",
                "stage": "llm_response",
                "metadata": {"duration_ms": llm_ms},
            },
            {
                "timestamp": now.isoformat(),
                "label": "Citations generated",
                "stage": "citation_generation",
                "metadata": {"count": len(citations)},
            },
            {"timestamp": now.isoformat(), "label": "Final response delivered", "stage": "final_answer"},
        ]

        performance_total = total_ms or 1.0
        performance = {
            "total_ms": total_ms,
            "segments": [
                {
                    "label": "Retrieval",
                    "duration_ms": retrieval_ms,
                    "percent": round((retrieval_ms / performance_total) * 100, 1),
                },
                {
                    "label": "LLM Generation",
                    "duration_ms": llm_ms,
                    "percent": round((llm_ms / performance_total) * 100, 1),
                },
                {
                    "label": "Citation Generation",
                    "duration_ms": citation_ms,
                    "percent": round((citation_ms / performance_total) * 100, 1),
                },
            ],
        }

        return {
            "pipeline": pipeline,
            "timeline": timeline,
            "performance": performance,
            "prompt_inspector": {
                "system_prompt_summary": (system_prompt or "")[:220] or None,
                "retrieved_context_preview": (user_prompt or "")[:320] or None,
                "document_count": len(doc_ids),
                "chunk_count": len(chunks),
                "estimated_context_tokens": estimated_tokens,
                "retrieval_query": retrieval_query,
            },
            "captured_at": datetime.now(UTC).isoformat(),
            "elapsed_since_request_ms": round((time.perf_counter() - trace_started) * 1000, 2),
        }


chat_service = ChatService()
