import logging
from uuid import UUID, uuid4

from fastapi import BackgroundTasks
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import bad_request
from app.discovery.base import DiscoveryResultItem
from app.discovery.registry import get_provider_registry
from app.models.discovery import DiscoveryImport, DiscoveryImportStatus, DiscoverySearch
from app.models.document import Document, DocumentStatus
from app.models.user import User
from app.models.workspace import ActivityType
from app.processing.pipeline import run_document_processing
from app.schemas.discovery import DiscoveryImportRead, DiscoveryImportRequest
from app.services.discovery_service import discovery_service
from app.services.project_service import project_service
from app.services.workspace_service import workspace_service
from app.storage.local import storage

logger = logging.getLogger(__name__)


class DiscoveryImportService:
    async def import_items(
        self,
        db: Session,
        user: User,
        payload: DiscoveryImportRequest,
        background_tasks: BackgroundTasks,
    ) -> list[DiscoveryImportRead]:
        project = project_service.get_project(db, user, payload.project_id)
        search: DiscoverySearch | None = None
        results_by_id: dict[str, dict] = {}

        if payload.search_id:
            search = discovery_service.get_search(db, user, payload.search_id)
            results_by_id = {r["external_id"]: r for r in (search.results or [])}

        registry = get_provider_registry()
        created: list[DiscoveryImportRead] = []

        for item in payload.items:
            snapshot = results_by_id.get(item.external_id)
            if snapshot is None:
                raise bad_request(f"Unknown discovery result: {item.external_id}")

            result_item = DiscoveryResultItem.from_dict(snapshot)
            provider = registry.get(result_item.source.value)
            if provider is None:
                raise bad_request(f"No provider for source: {result_item.source.value}")

            import_record = DiscoveryImport(
                user_id=user.id,
                search_id=search.id if search else None,
                project_id=project.id,
                external_id=result_item.external_id,
                source=result_item.source.value,
                title=result_item.title[:512],
                status=DiscoveryImportStatus.downloading,
                result_snapshot=snapshot,
            )
            db.add(import_record)
            db.commit()
            db.refresh(import_record)

            try:
                document = await self._download_and_store(
                    db, user, project.id, result_item, provider, import_record.id
                )
                import_record.document_id = document.id
                import_record.status = DiscoveryImportStatus.processing
                workspace_service.log_activity(
                    db,
                    user,
                    ActivityType.document_imported,
                    f"Imported paper: {result_item.title}",
                    project_id=project.id,
                    document_id=document.id,
                )
                db.commit()

                background_tasks.add_task(run_document_processing, document.id)
                background_tasks.add_task(self._finalize_import, import_record.id, document.id)

                created.append(self._to_read(import_record))
            except Exception as exc:
                logger.exception("Discovery import failed for %s", item.external_id)
                import_record.status = DiscoveryImportStatus.failed
                import_record.error_message = str(exc)[:500]
                db.commit()
                created.append(self._to_read(import_record))

        return created

    async def _download_and_store(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        item: DiscoveryResultItem,
        provider,
        import_id: UUID,
    ) -> Document:
        content: bytes | None = None
        mime_type = "application/pdf"
        filename = self._safe_filename(item.title)

        if item.pdf_url:
            content = await provider.fetch_pdf(item)
        if content is None:
            content = await provider.fetch_pdf(item)
        if content is None and item.abstract:
            content = self._build_text_document(item)
            mime_type = "text/plain"
            filename = f"{filename}.txt"
        elif content is not None and not content.startswith(b"%PDF"):
            mime_type = "text/plain"
            if not filename.endswith(".txt"):
                filename = f"{filename}.txt"

        if content is None or len(content) == 0:
            raise bad_request(f"Could not download content for: {item.title}")

        if len(content) > settings.max_upload_size_bytes:
            raise bad_request(f"Downloaded file exceeds maximum size for: {item.title}")

        document_id = uuid4()
        if mime_type == "application/pdf" and not filename.endswith(".pdf"):
            filename = f"{filename}.pdf"
        storage_path = storage.save(user.id, project_id, document_id, filename, content)

        document = Document(
            id=document_id,
            project_id=project_id,
            user_id=user.id,
            title=item.title[:255],
            original_filename=filename,
            mime_type=mime_type,
            file_size=len(content),
            storage_path=storage_path,
            status=DocumentStatus.pending,
            metadata_={
                "discovery_import_id": str(import_id),
                "discovery_external_id": item.external_id,
                "discovery_source": item.source.value,
                "discovery_url": item.url,
                "authors": item.authors,
                "publication_date": item.publication_date,
            },
        )
        db.add(document)
        db.commit()
        db.refresh(document)
        return document

    def _build_text_document(self, item: DiscoveryResultItem) -> bytes:
        lines = [
            f"# {item.title}",
            "",
            f"Source: {item.source.value}",
            f"URL: {item.url}",
        ]
        if item.authors:
            lines.append(f"Authors: {', '.join(item.authors)}")
        if item.publication_date:
            lines.append(f"Date: {item.publication_date}")
        lines.extend(["", "## Abstract", "", item.abstract or "No abstract available."])
        return "\n".join(lines).encode("utf-8")

    def _safe_filename(self, title: str) -> str:
        safe = "".join(c if c.isalnum() or c in " -_" else "_" for c in title)
        return (safe[:80] or "discovery_import").strip()

    def _finalize_import(self, import_id: UUID, document_id: UUID) -> None:
        from app.db.session import SessionLocal

        db = SessionLocal()
        try:
            import_record = db.get(DiscoveryImport, import_id)
            document = db.get(Document, document_id)
            if import_record is None:
                return
            if document is None:
                import_record.status = DiscoveryImportStatus.failed
                import_record.error_message = "Document not found after processing"
            elif document.status == DocumentStatus.completed:
                import_record.status = DiscoveryImportStatus.completed
            elif document.status == DocumentStatus.failed:
                import_record.status = DiscoveryImportStatus.failed
                import_record.error_message = document.error_message
            else:
                import_record.status = DiscoveryImportStatus.processing
            db.commit()
        finally:
            db.close()

    def list_imports(self, db: Session, user: User, limit: int = 30) -> list[DiscoveryImportRead]:
        imports = list(
            db.scalars(
                select(DiscoveryImport)
                .where(DiscoveryImport.user_id == user.id)
                .order_by(DiscoveryImport.created_at.desc())
                .limit(limit)
            ).all()
        )
        return [self._to_read(row) for row in imports]

    def _to_read(self, row: DiscoveryImport) -> DiscoveryImportRead:
        return DiscoveryImportRead(
            id=row.id,
            project_id=row.project_id,
            document_id=row.document_id,
            external_id=row.external_id,
            source=row.source,
            title=row.title,
            status=row.status.value,
            error_message=row.error_message,
            created_at=row.created_at.isoformat(),
        )


discovery_import_service = DiscoveryImportService()
