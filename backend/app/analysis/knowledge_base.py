from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, not_found
from app.models.document import Document, DocumentStatus
from app.models.document_knowledge import DocumentKnowledge, KnowledgeStatus
from app.models.user import User
from app.schemas.knowledge import ExtractedKnowledgeSchema
from app.services.project_service import project_service


class ProjectDocumentKnowledge:
    def __init__(
        self,
        document_id: UUID,
        document_title: str,
        original_filename: str,
        knowledge: ExtractedKnowledgeSchema | None,
    ) -> None:
        self.document_id = document_id
        self.document_title = document_title
        self.original_filename = original_filename
        self.knowledge = knowledge


class ProjectKnowledgeBase:
    COMPARE_FIELDS = [
        ("Objectives", "objectives"),
        ("Methodology", "methodology"),
        ("Technologies", "technologies_used"),
        ("Dataset", "dataset_used"),
        ("Algorithms", "algorithms_mentioned"),
        ("Results", "results"),
        ("Limitations", "limitations"),
        ("Future Work", "future_work"),
    ]

    def load_project_knowledge(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_ids: list[UUID] | None = None,
    ) -> list[ProjectDocumentKnowledge]:
        project_service.get_project(db, user, project_id)

        stmt = (
            select(Document, DocumentKnowledge)
            .outerjoin(DocumentKnowledge, DocumentKnowledge.document_id == Document.id)
            .where(
                Document.project_id == project_id,
                Document.user_id == user.id,
                Document.status == DocumentStatus.completed,
            )
            .order_by(Document.created_at)
        )
        if document_ids:
            stmt = stmt.where(Document.id.in_(document_ids))

        rows = db.execute(stmt).all()
        if document_ids and len(rows) != len(document_ids):
            raise not_found("One or more documents")

        results: list[ProjectDocumentKnowledge] = []
        for document, knowledge_record in rows:
            knowledge = None
            if (
                knowledge_record is not None
                and knowledge_record.status == KnowledgeStatus.completed
                and knowledge_record.knowledge_data
            ):
                knowledge = ExtractedKnowledgeSchema.model_validate(
                    knowledge_record.knowledge_data
                )
            results.append(
                ProjectDocumentKnowledge(
                    document_id=document.id,
                    document_title=document.title,
                    original_filename=document.original_filename,
                    knowledge=knowledge,
                )
            )
        return results

    def require_knowledge(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        min_documents: int = 1,
    ) -> list[ProjectDocumentKnowledge]:
        items = self.load_project_knowledge(db, user, project_id)
        if len(items) < min_documents:
            raise bad_request(f"At least {min_documents} completed document(s) required")
        with_knowledge = [item for item in items if item.knowledge is not None]
        if not with_knowledge:
            raise bad_request(
                "No extracted knowledge available. Wait for document processing or re-extract insights."
            )
        return items

    def format_knowledge_context(self, items: list[ProjectDocumentKnowledge]) -> str:
        parts: list[str] = []
        for item in items:
            if item.knowledge is None:
                parts.append(f"DOCUMENT: {item.document_title}\n(no structured knowledge)\n")
                continue
            k = item.knowledge
            parts.append(
                f"DOCUMENT: {item.document_title} (ID: {item.document_id})\n"
                f"Type: {k.document_type.value}\n"
                f"Topic: {k.main_topic or 'N/A'}\n"
                f"Problem: {k.problem_statement or 'N/A'}\n"
                f"Objectives: {', '.join(k.objectives or []) or 'N/A'}\n"
                f"Methodology: {k.methodology or 'N/A'}\n"
                f"Technologies: {', '.join(k.technologies_used or []) or 'N/A'}\n"
                f"Dataset: {k.dataset_used or 'N/A'}\n"
                f"Algorithms: {', '.join(k.algorithms_mentioned or []) or 'N/A'}\n"
                f"Key Findings: {'; '.join(k.key_findings or []) or 'N/A'}\n"
                f"Results: {k.results or 'N/A'}\n"
                f"Limitations: {'; '.join(k.limitations or []) or 'N/A'}\n"
                f"Future Work: {'; '.join(k.future_work or []) or 'N/A'}\n"
                f"Keywords: {', '.join(k.keywords or []) or 'N/A'}\n"
            )
        return "\n---\n".join(parts)

    def field_value(self, knowledge: ExtractedKnowledgeSchema | None, field_key: str) -> str | None:
        if knowledge is None:
            return None
        value = getattr(knowledge, field_key, None)
        if value is None:
            return None
        if isinstance(value, list):
            return "; ".join(str(item) for item in value) if value else None
        return str(value)


project_knowledge_base = ProjectKnowledgeBase()
