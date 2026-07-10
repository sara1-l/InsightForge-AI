from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.retrieval.embeddings import embedding_service
from app.retrieval.ranking import enrich_result
from app.services.project_service import project_service


class RetrievalService:
    def count_searchable_documents(
        self,
        db: Session,
        user: User,
        project_id: UUID | None = None,
    ) -> int:
        stmt = (
            select(func.count(func.distinct(Document.id)))
            .select_from(Document)
            .join(DocumentChunk, DocumentChunk.document_id == Document.id)
            .where(
                Document.user_id == user.id,
                Document.status == DocumentStatus.completed,
            )
        )
        if project_id is not None:
            stmt = stmt.where(Document.project_id == project_id)
        return db.scalar(stmt) or 0

    def semantic_search(
        self,
        db: Session,
        user: User,
        query: str,
        project_id: UUID | None = None,
        document_id: UUID | None = None,
        top_k: int | None = None,
    ) -> list[dict]:
        normalized_query = query.strip()
        if not normalized_query:
            return []

        limit = top_k or settings.retrieval_top_k
        query_embedding = embedding_service.encode_query(normalized_query)
        distance = DocumentChunk.embedding.cosine_distance(query_embedding)

        stmt = (
            select(
                DocumentChunk,
                Document,
                (1 - distance).label("similarity_score"),
            )
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                Document.user_id == user.id,
                Document.status == DocumentStatus.completed,
            )
            .order_by(distance)
            .limit(limit)
        )

        if project_id is not None:
            project_service.get_project(db, user, project_id)
            stmt = stmt.where(Document.project_id == project_id)

        if document_id is not None:
            stmt = stmt.where(Document.id == document_id)

        rows = db.execute(stmt).all()
        results = self._format_results(rows)
        return [enrich_result(item, normalized_query, rank) for rank, item in enumerate(results, start=1)]

    def semantic_search_diverse(
        self,
        db: Session,
        user: User,
        query: str,
        project_id: UUID | None = None,
        document_ids: list[UUID] | None = None,
        per_document_k: int | None = None,
    ) -> list[dict]:
        """Retrieve top chunks per document for fair cross-document representation."""
        normalized_query = query.strip()
        if not normalized_query:
            return []

        per_k = per_document_k or settings.project_intelligence_per_doc_k
        fetch_limit = max(settings.retrieval_top_k, per_k * 20)

        all_chunks = self.semantic_search(
            db,
            user,
            normalized_query,
            project_id=project_id,
            document_id=None,
            top_k=fetch_limit,
        )

        if document_ids is not None:
            allowed = {str(doc_id) for doc_id in document_ids}
            all_chunks = [
                chunk for chunk in all_chunks if str(chunk["document_id"]) in allowed
            ]

        per_doc: dict[str, list[dict]] = {}
        for chunk in all_chunks:
            doc_key = str(chunk["document_id"])
            bucket = per_doc.setdefault(doc_key, [])
            if len(bucket) < per_k:
                bucket.append(chunk)

        merged: list[dict] = []
        for chunks in per_doc.values():
            merged.extend(chunks)
        merged.sort(key=lambda item: item["similarity_score"], reverse=True)
        return merged

    def _format_results(self, rows) -> list[dict]:
        return [
            {
                "chunk_id": chunk.id,
                "document_id": document.id,
                "document_title": document.title,
                "chunk_index": chunk.chunk_index,
                "chunk_text": chunk.chunk_text,
                "page_number": self._extract_page_number(chunk.chunk_metadata),
                "chunk_length": len(chunk.chunk_text),
                "highlighted_passage": chunk.chunk_text[:320],
                "metadata": chunk.chunk_metadata or {},
                "similarity_score": round(float(similarity_score), 4),
            }
            for chunk, document, similarity_score in rows
        ]

    def _extract_page_number(self, metadata: dict | None) -> int | None:
        if not metadata:
            return None
        page = metadata.get("page_number", metadata.get("page"))
        if isinstance(page, int):
            return page
        if isinstance(page, str) and page.isdigit():
            return int(page)
        return None


retrieval_service = RetrievalService()
