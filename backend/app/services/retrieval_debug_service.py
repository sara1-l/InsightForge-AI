import time
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.chat.prompts import build_context_block, build_system_prompt, build_user_prompt
from app.core.config import settings
from app.core.exceptions import not_found
from app.llm.service import llm_service
from app.models.document import Document, DocumentStatus
from app.models.document_chunk import DocumentChunk
from app.models.user import User
from app.retrieval.embeddings import embedding_service
from app.retrieval.ranking import estimate_tokens, group_results_by_document
from app.services.project_service import project_service
from app.services.retrieval_service import retrieval_service


class RetrievalDebugService:
    def get_project_stats(self, db: Session, user: User, project_id: UUID) -> dict:
        project_service.get_project(db, user, project_id)

        documents = db.scalars(
            select(Document)
            .where(Document.project_id == project_id, Document.user_id == user.id)
            .order_by(Document.created_at)
        ).all()

        document_stats = []
        total_chunks = 0
        total_embeddings = 0
        indexed_documents = 0
        total_chars = 0

        for document in documents:
            chunk_rows = db.scalars(
                select(DocumentChunk).where(DocumentChunk.document_id == document.id)
            ).all()
            chunk_count = len(chunk_rows)

            if chunk_count > 0:
                indexed_documents += 1
            total_chunks += chunk_count
            total_embeddings += chunk_count
            char_sum = sum(len(chunk.chunk_text) for chunk in chunk_rows)
            total_chars += char_sum
            avg_chunk = round(char_sum / chunk_count, 1) if chunk_count else None

            metadata = document.metadata_ or {}
            document_stats.append(
                {
                    "document_id": document.id,
                    "document_title": document.title,
                    "status": document.status.value,
                    "chunk_count": chunk_count,
                    "embedding_count": chunk_count,
                    "is_indexed": chunk_count > 0,
                    "avg_chunk_size": avg_chunk,
                    "processing_time": metadata.get("processing_time"),
                    "extraction_method": metadata.get("extraction_method"),
                }
            )

        avg_chunk_size = round(total_chars / total_chunks, 1) if total_chunks else None
        avg_chunks_per_doc = (
            round(total_chunks / indexed_documents, 1) if indexed_documents else None
        )

        return {
            "project_id": project_id,
            "document_count": len(documents),
            "indexed_document_count": indexed_documents,
            "total_chunks": total_chunks,
            "total_embeddings": total_embeddings,
            "avg_chunk_size": avg_chunk_size,
            "avg_chunks_per_document": avg_chunks_per_doc,
            "embedding_model": settings.embedding_model,
            "embedding_dimension": settings.embedding_dimension,
            "chunk_size": settings.chunk_size,
            "chunk_overlap": settings.chunk_overlap,
            "documents": document_stats,
        }

    def get_document_chunks(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        document_id: UUID,
    ) -> dict:
        project_service.get_project(db, user, project_id)
        document = db.scalar(
            select(Document).where(
                Document.id == document_id,
                Document.project_id == project_id,
                Document.user_id == user.id,
            )
        )
        if document is None:
            raise not_found("Document")

        chunks = db.scalars(
            select(DocumentChunk)
            .where(DocumentChunk.document_id == document_id)
            .order_by(DocumentChunk.chunk_index)
        ).all()

        return {
            "document_id": document.id,
            "document_title": document.title,
            "chunk_count": len(chunks),
            "embedding_count": len(chunks),
            "chunks": [self._serialize_chunk(chunk) for chunk in chunks],
        }

    def get_project_chunks_overview(self, db: Session, user: User, project_id: UUID) -> dict:
        project_service.get_project(db, user, project_id)

        rows = db.execute(
            select(DocumentChunk, Document)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                Document.project_id == project_id,
                Document.user_id == user.id,
            )
            .order_by(Document.title, DocumentChunk.chunk_index)
        ).all()

        return {
            "project_id": project_id,
            "total_chunks": len(rows),
            "total_embeddings": len(rows),
            "chunks": [
                {
                    **self._serialize_chunk(chunk),
                    "document_id": document.id,
                    "document_title": document.title,
                }
                for chunk, document in rows
            ],
        }

    def inspect_retrieval(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        query: str,
        top_k: int = 10,
        simulate_llm: bool = False,
    ) -> dict:
        started = time.perf_counter()
        project_service.get_project(db, user, project_id)

        embed_started = time.perf_counter()
        embedding = embedding_service.encode_query(query)
        embedding_ms = round((time.perf_counter() - embed_started) * 1000, 2)

        retrieval_started = time.perf_counter()
        results = retrieval_service.semantic_search(
            db, user, query, project_id=project_id, top_k=top_k
        )
        retrieval_ms = round((time.perf_counter() - retrieval_started) * 1000, 2)

        chunks_searched = db.scalar(
            select(func.count())
            .select_from(DocumentChunk)
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                Document.project_id == project_id,
                Document.user_id == user.id,
                Document.status == DocumentStatus.completed,
            )
        ) or 0

        documents_searched = retrieval_service.count_searchable_documents(
            db, user, project_id
        )

        inspect_chunks = [
            {
                "chunk_id": item["chunk_id"],
                "document_id": item["document_id"],
                "document_title": item["document_title"],
                "chunk_index": item["chunk_index"],
                "rank": item.get("rank", index + 1),
                "similarity_score": item["similarity_score"],
                "similarity_percent": item.get(
                    "similarity_percent", round(item["similarity_score"] * 100, 1)
                ),
                "char_count": item.get("char_count", len(item["chunk_text"])),
                "token_estimate": item.get("token_estimate", estimate_tokens(item["chunk_text"])),
                "match_highlights": item.get("match_highlights", []),
                "chunk_preview": item["chunk_text"][:400],
            }
            for index, item in enumerate(results)
        ]

        grouped = group_results_by_document(results)
        llm_context = build_context_block(results)
        llm_ms = None
        llm_response = None
        provider = None
        model = None

        if simulate_llm and results:
            llm_started = time.perf_counter()
            config = llm_service.get_active_config()
            provider = config["provider"]
            model = config["model"]
            system_prompt = build_system_prompt("chat")
            user_prompt = build_user_prompt(query, results)
            try:
                llm_response = llm_service.generate_response(system_prompt, user_prompt)[:500]
            except Exception as exc:
                llm_response = f"LLM error: {exc}"
            llm_ms = round((time.perf_counter() - llm_started) * 1000, 2)

        total_ms = round((time.perf_counter() - started) * 1000, 2)

        return {
            "query": query,
            "project_id": project_id,
            "embedding_model": settings.embedding_model,
            "embedding_dimension": settings.embedding_dimension,
            "embedding_preview": [round(float(v), 6) for v in list(embedding)[:8]],
            "documents_searched": documents_searched,
            "chunks_searched": chunks_searched,
            "chunks_returned": len(results),
            "retrieval_ms": retrieval_ms,
            "embedding_ms": embedding_ms,
            "results": inspect_chunks,
            "grouped_by_document": grouped,
            "llm_context_preview": llm_context[:3000] if results else None,
            "llm_context_char_count": len(llm_context) if results else None,
            "llm_context_token_estimate": estimate_tokens(llm_context) if results else None,
            "llm_provider": provider,
            "llm_model": model,
            "llm_response_preview": llm_response,
            "llm_ms": llm_ms,
            "total_ms": total_ms,
        }

    def _serialize_chunk(self, chunk: DocumentChunk) -> dict:
        vector = list(chunk.embedding)
        norm = sum(value * value for value in vector) ** 0.5
        return {
            "chunk_id": chunk.id,
            "chunk_index": chunk.chunk_index,
            "chunk_text": chunk.chunk_text,
            "chunk_metadata": chunk.chunk_metadata,
            "char_count": len(chunk.chunk_text),
            "token_estimate": estimate_tokens(chunk.chunk_text),
            "embedding_dimension": len(vector),
            "embedding_norm": round(norm, 6),
            "embedding_preview": [round(value, 6) for value in vector[:8]],
            "has_embedding": len(vector) > 0,
            "created_at": chunk.created_at,
        }


retrieval_debug_service = RetrievalDebugService()
