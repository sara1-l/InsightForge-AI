from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class SemanticSearchRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    project_id: UUID | None = None
    top_k: int | None = Field(default=None, ge=1, le=50)


class SemanticSearchResult(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_title: str
    chunk_index: int
    chunk_text: str
    similarity_score: float
    similarity_percent: float | None = None
    rank: int | None = None
    match_highlights: list[str] = Field(default_factory=list)
    char_count: int | None = None
    token_estimate: int | None = None


class DocumentResultGroup(BaseModel):
    document_id: UUID
    document_title: str
    best_similarity_score: float
    best_similarity_percent: float
    chunk_count: int
    chunks: list[SemanticSearchResult]


class SemanticSearchResponse(BaseModel):
    query: str
    results: list[SemanticSearchResult]
    grouped_results: list[DocumentResultGroup] = Field(default_factory=list)
    matched_document_count: int = 0
    searched_document_count: int = 0
    project_id: UUID | None = None
    retrieval_ms: float | None = None


class DocumentRetrievalStats(BaseModel):
    document_id: UUID
    document_title: str
    status: str
    chunk_count: int
    embedding_count: int
    is_indexed: bool
    avg_chunk_size: float | None = None
    processing_time: float | None = None
    extraction_method: str | None = None


class ProjectRetrievalStatsResponse(BaseModel):
    project_id: UUID
    document_count: int
    indexed_document_count: int
    total_chunks: int
    total_embeddings: int
    avg_chunk_size: float | None = None
    avg_chunks_per_document: float | None = None
    embedding_model: str
    embedding_dimension: int
    chunk_size: int
    chunk_overlap: int
    documents: list[DocumentRetrievalStats]


class ChunkDebugRead(BaseModel):
    chunk_id: UUID
    chunk_index: int
    chunk_text: str
    chunk_metadata: dict
    char_count: int
    token_estimate: int | None = None
    embedding_dimension: int
    embedding_norm: float
    embedding_preview: list[float]
    has_embedding: bool = True
    created_at: datetime


class DocumentChunksDebugResponse(BaseModel):
    document_id: UUID
    document_title: str
    chunk_count: int
    embedding_count: int
    chunks: list[ChunkDebugRead]


class ProjectChunkOverviewItem(ChunkDebugRead):
    document_id: UUID
    document_title: str


class ProjectChunksOverviewResponse(BaseModel):
    project_id: UUID
    total_chunks: int
    total_embeddings: int
    chunks: list[ProjectChunkOverviewItem]


class RetrievalInspectRequest(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=10, ge=1, le=50)
    simulate_llm: bool = False


class RetrievalInspectChunk(BaseModel):
    chunk_id: UUID
    document_id: UUID
    document_title: str
    chunk_index: int
    rank: int
    similarity_score: float
    similarity_percent: float
    char_count: int
    token_estimate: int
    match_highlights: list[str]
    chunk_preview: str


class RetrievalInspectResponse(BaseModel):
    query: str
    project_id: UUID
    embedding_model: str
    embedding_dimension: int
    embedding_preview: list[float]
    documents_searched: int
    chunks_searched: int
    chunks_returned: int
    retrieval_ms: float
    embedding_ms: float
    results: list[RetrievalInspectChunk]
    grouped_by_document: list[DocumentResultGroup]
    llm_context_preview: str | None = None
    llm_context_char_count: int | None = None
    llm_context_token_estimate: int | None = None
    llm_provider: str | None = None
    llm_model: str | None = None
    llm_response_preview: str | None = None
    llm_ms: float | None = None
    total_ms: float
