from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.core.rate_limit import upload_rate_limit
from app.db.session import get_db
from app.models.document import DocumentStatus
from app.models.user import User
from app.schemas.document import (
    DocumentList,
    DocumentMetadataRead,
    DocumentRead,
    DocumentTablesRead,
    DocumentTextRead,
    ProcessingLogList,
    ProcessingStatusRead,
)
from app.schemas.knowledge import (
    DocumentKnowledgeRead,
    InsightActionRequest,
    InsightActionResponse,
)
from app.services.document_service import document_service
from app.services.indexing_service import indexing_service
from app.services.knowledge_extraction_service import knowledge_extraction_service

router = APIRouter(tags=["documents"])


def _to_document_read(document) -> DocumentRead:
    return DocumentRead.model_validate(
        {
            **document.__dict__,
            "metadata_": document.metadata_,
            "trust_badges": [
                badge.model_dump(mode="json")
                for badge in document_service.build_trust_badges(document)
            ],
        }
    )


@router.get("/projects/{project_id}/documents", response_model=DocumentList)
def list_documents(
    project_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=100)] = 100,
) -> DocumentList:
    items, total = document_service.list_documents(db, current_user, project_id, skip, limit)
    return DocumentList(
        items=[_to_document_read(d) for d in items],
        total=total,
    )


@router.post("/projects/{project_id}/documents", response_model=DocumentRead, status_code=201)
async def upload_document(
    project_id: UUID,
    background_tasks: BackgroundTasks,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
    _: Annotated[None, Depends(upload_rate_limit)],
    file: Annotated[UploadFile, File()],
    title: Annotated[str | None, Form()] = None,
) -> DocumentRead:
    document = await document_service.create_document(
        db, current_user, project_id, file, title, background_tasks
    )
    return _to_document_read(document)


@router.get("/projects/{project_id}/documents/{document_id}", response_model=DocumentRead)
def get_document(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentRead:
    document = document_service.get_document(db, current_user, project_id, document_id)
    return _to_document_read(document)


@router.get("/projects/{project_id}/documents/{document_id}/text", response_model=DocumentTextRead)
def get_document_text(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentTextRead:
    document = document_service.get_document_text(db, current_user, project_id, document_id)
    return DocumentTextRead(
        document_id=document.id,
        text=document.extracted_text or "",
        status=document.status,
        extraction_method=document.metadata_.get("extraction_method"),
    )


@router.get("/projects/{project_id}/documents/{document_id}/tables", response_model=DocumentTablesRead)
def get_document_tables(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentTablesRead:
    document = document_service.get_document_tables(db, current_user, project_id, document_id)
    tables = document.tables_data or []
    return DocumentTablesRead(
        document_id=document.id,
        tables=tables,
        table_count=len(tables),
    )


@router.get(
    "/projects/{project_id}/documents/{document_id}/metadata",
    response_model=DocumentMetadataRead,
)
def get_document_metadata(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentMetadataRead:
    document = document_service.get_document(db, current_user, project_id, document_id)
    return DocumentMetadataRead(document_id=document.id, metadata=document.metadata_)


@router.get(
    "/projects/{project_id}/documents/{document_id}/processing-status",
    response_model=ProcessingStatusRead,
)
def get_processing_status(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProcessingStatusRead:
    document = document_service.get_document(db, current_user, project_id, document_id)
    return ProcessingStatusRead(
        document_id=document.id,
        status=document.status,
        error_message=document.error_message,
        is_complete=document.status == DocumentStatus.completed,
        has_text=bool(document.extracted_text),
        has_tables=bool(document.tables_data),
    )


@router.get(
    "/projects/{project_id}/documents/{document_id}/logs",
    response_model=ProcessingLogList,
)
def get_processing_logs(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> ProcessingLogList:
    logs = document_service.get_processing_logs(db, current_user, project_id, document_id)
    return ProcessingLogList(items=logs, total=len(logs))


@router.delete("/projects/{project_id}/documents/{document_id}", status_code=204)
def delete_document(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> None:
    document_service.delete_document(db, current_user, project_id, document_id)


@router.get("/projects/{project_id}/documents/{document_id}/download")
def download_document(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> Response:
    document, content = document_service.read_document_file(
        db, current_user, project_id, document_id
    )
    return Response(
        content=content,
        media_type=document.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{document.original_filename}"',
        },
    )


@router.post("/projects/{project_id}/documents/{document_id}/reindex")
def reindex_document(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> dict[str, int | str]:
    chunk_count = indexing_service.reindex_document(db, current_user, project_id, document_id)
    return {
        "message": "Document reindexed successfully",
        "chunk_count": chunk_count,
    }


@router.get(
    "/projects/{project_id}/documents/{document_id}/insights",
    response_model=DocumentKnowledgeRead,
)
def get_document_insights(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentKnowledgeRead:
    record = knowledge_extraction_service.get_knowledge(db, current_user, project_id, document_id)
    return knowledge_extraction_service.to_read_model(record)


@router.post(
    "/projects/{project_id}/documents/{document_id}/insights/regenerate",
    response_model=DocumentKnowledgeRead,
)
def regenerate_document_insights(
    project_id: UUID,
    document_id: UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> DocumentKnowledgeRead:
    record = knowledge_extraction_service.regenerate(db, current_user, project_id, document_id)
    return knowledge_extraction_service.to_read_model(record)


@router.post(
    "/projects/{project_id}/documents/{document_id}/insights/action",
    response_model=InsightActionResponse,
)
def run_insight_action(
    project_id: UUID,
    document_id: UUID,
    payload: InsightActionRequest,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_user)],
) -> InsightActionResponse:
    result = knowledge_extraction_service.run_insight_action(
        db, current_user, project_id, document_id, payload.action
    )
    return InsightActionResponse(
        action=payload.action,
        content=result["content"],
        confidence=result["confidence"],
        low_confidence=result["low_confidence"],
        citations=result["citations"],
    )
