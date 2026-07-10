from __future__ import annotations

from datetime import UTC, datetime
from io import BytesIO
from uuid import UUID

from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import bad_request, forbidden, not_found
from app.models.chat import ChatMessage
from app.models.discovery import DiscoverySearch
from app.models.document import Document
from app.models.document_knowledge import DocumentKnowledge
from app.models.research_project import ResearchProject
from app.models.user import User
from app.models.workspace import (
    ActivityLog,
    ActivityType,
    Bookmark,
    Favorite,
    ReadingState,
    ReadingStatus,
    Tag,
    TagAssignment,
    WorkspaceNote,
)
from app.schemas.workspace import (
    BookmarkCreate,
    FavoriteCreate,
    GlobalSearchResponse,
    GlobalSearchResult,
    ProjectDashboardSummary,
    ReadingStatusUpdate,
    TagAssignmentCreate,
    TagCreate,
    WorkspaceNoteCreate,
    WorkspaceNoteUpdate,
)
from app.services.project_service import project_service


class WorkspaceService:
    def _ensure_project_access(self, db: Session, user: User, project_id: UUID | None) -> None:
        if project_id is not None:
            project_service.get_project(db, user, project_id)

    def _ensure_document_access(self, db: Session, user: User, project_id: UUID | None, document_id: UUID | None) -> None:
        if document_id is None:
            return
        document = db.get(Document, document_id)
        if document is None:
            raise not_found("Document")
        if document.user_id != user.id:
            raise forbidden()
        if project_id is not None and document.project_id != project_id:
            raise bad_request("Document does not belong to the specified project")

    def log_activity(
        self,
        db: Session,
        user: User,
        activity_type: ActivityType,
        title: str,
        *,
        project_id: UUID | None = None,
        document_id: UUID | None = None,
        description: str | None = None,
        metadata: dict | None = None,
    ) -> ActivityLog:
        entry = ActivityLog(
            user_id=user.id,
            project_id=project_id,
            document_id=document_id,
            activity_type=activity_type,
            title=title,
            description=description,
            metadata_=metadata or {},
        )
        db.add(entry)
        db.flush()
        return entry

    def create_note(self, db: Session, user: User, payload: WorkspaceNoteCreate) -> WorkspaceNote:
        self._ensure_project_access(db, user, payload.project_id)
        self._ensure_document_access(db, user, payload.project_id, payload.document_id)
        note = WorkspaceNote(user_id=user.id, **payload.model_dump())
        db.add(note)
        self.log_activity(
            db,
            user,
            ActivityType.note_created,
            f"Created note: {payload.title}",
            project_id=payload.project_id,
            document_id=payload.document_id,
        )
        db.commit()
        db.refresh(note)
        return note

    def list_notes(
        self,
        db: Session,
        user: User,
        *,
        project_id: UUID | None = None,
        document_id: UUID | None = None,
        chat_message_id: UUID | None = None,
    ) -> list[WorkspaceNote]:
        stmt = select(WorkspaceNote).where(WorkspaceNote.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(WorkspaceNote.project_id == project_id)
        if document_id is not None:
            stmt = stmt.where(WorkspaceNote.document_id == document_id)
        if chat_message_id is not None:
            stmt = stmt.where(WorkspaceNote.chat_message_id == chat_message_id)
        return list(db.scalars(stmt.order_by(WorkspaceNote.updated_at.desc())).all())

    def update_note(self, db: Session, user: User, note_id: UUID, payload: WorkspaceNoteUpdate) -> WorkspaceNote:
        note = db.get(WorkspaceNote, note_id)
        if note is None:
            raise not_found("Note")
        if note.user_id != user.id:
            raise forbidden()
        if payload.title is not None:
            note.title = payload.title
        if payload.content is not None:
            note.content = payload.content
        self.log_activity(
            db,
            user,
            ActivityType.note_updated,
            f"Updated note: {note.title}",
            project_id=note.project_id,
            document_id=note.document_id,
        )
        db.commit()
        db.refresh(note)
        return note

    def delete_note(self, db: Session, user: User, note_id: UUID) -> None:
        note = db.get(WorkspaceNote, note_id)
        if note is None:
            raise not_found("Note")
        if note.user_id != user.id:
            raise forbidden()
        db.delete(note)
        db.commit()

    def create_bookmark(self, db: Session, user: User, payload: BookmarkCreate) -> Bookmark:
        self._ensure_project_access(db, user, payload.project_id)
        self._ensure_document_access(db, user, payload.project_id, payload.document_id)
        bookmark = Bookmark(user_id=user.id, **payload.model_dump())
        db.add(bookmark)
        self.log_activity(
            db,
            user,
            ActivityType.bookmark_created,
            f"Bookmarked: {payload.title}",
            project_id=payload.project_id,
            document_id=payload.document_id,
        )
        db.commit()
        db.refresh(bookmark)
        return bookmark

    def list_bookmarks(self, db: Session, user: User, project_id: UUID | None = None) -> list[Bookmark]:
        stmt = select(Bookmark).where(Bookmark.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(Bookmark.project_id == project_id)
        return list(db.scalars(stmt.order_by(Bookmark.created_at.desc())).all())

    def delete_bookmark(self, db: Session, user: User, bookmark_id: UUID) -> None:
        bookmark = db.get(Bookmark, bookmark_id)
        if bookmark is None:
            raise not_found("Bookmark")
        if bookmark.user_id != user.id:
            raise forbidden()
        db.delete(bookmark)
        db.commit()

    def create_favorite(self, db: Session, user: User, payload: FavoriteCreate) -> Favorite:
        self._ensure_project_access(db, user, payload.project_id)
        self._ensure_document_access(db, user, payload.project_id, payload.document_id)
        favorite = db.scalar(
            select(Favorite).where(
                Favorite.user_id == user.id,
                Favorite.target_type == payload.target_type,
                Favorite.target_id == payload.target_id,
            )
        )
        if favorite is not None:
            return favorite
        favorite = Favorite(user_id=user.id, **payload.model_dump())
        db.add(favorite)
        self.log_activity(
            db,
            user,
            ActivityType.favorite_added,
            f"Favorited: {payload.title}",
            project_id=payload.project_id,
            document_id=payload.document_id,
        )
        db.commit()
        db.refresh(favorite)
        return favorite

    def list_favorites(self, db: Session, user: User) -> list[Favorite]:
        return list(
            db.scalars(
                select(Favorite).where(Favorite.user_id == user.id).order_by(Favorite.created_at.desc())
            ).all()
        )

    def delete_favorite(self, db: Session, user: User, favorite_id: UUID) -> None:
        favorite = db.get(Favorite, favorite_id)
        if favorite is None:
            raise not_found("Favorite")
        if favorite.user_id != user.id:
            raise forbidden()
        db.delete(favorite)
        db.commit()

    def create_tag(self, db: Session, user: User, payload: TagCreate) -> Tag:
        existing = db.scalar(
            select(Tag).where(Tag.user_id == user.id, func.lower(Tag.name) == payload.name.lower())
        )
        if existing is not None:
            return existing
        tag = Tag(user_id=user.id, **payload.model_dump())
        db.add(tag)
        db.commit()
        db.refresh(tag)
        return tag

    def list_tags(self, db: Session, user: User, query: str | None = None) -> list[Tag]:
        stmt = select(Tag).where(Tag.user_id == user.id)
        if query:
            stmt = stmt.where(Tag.name.ilike(f"%{query}%"))
        return list(db.scalars(stmt.order_by(Tag.name.asc())).all())

    def assign_tag(self, db: Session, user: User, payload: TagAssignmentCreate) -> TagAssignment:
        tag = db.get(Tag, payload.tag_id)
        if tag is None:
            raise not_found("Tag")
        if tag.user_id != user.id:
            raise forbidden()
        assignment = TagAssignment(user_id=user.id, **payload.model_dump())
        db.add(assignment)
        self.log_activity(
            db,
            user,
            ActivityType.tag_applied,
            f"Applied tag: {tag.name}",
            project_id=payload.project_id,
            document_id=payload.document_id,
        )
        db.commit()
        db.refresh(assignment)
        return assignment

    def list_tag_assignments(
        self,
        db: Session,
        user: User,
        *,
        project_id: UUID | None = None,
        document_id: UUID | None = None,
        note_id: UUID | None = None,
        bookmark_id: UUID | None = None,
    ) -> list[TagAssignment]:
        stmt = select(TagAssignment).where(TagAssignment.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(TagAssignment.project_id == project_id)
        if document_id is not None:
            stmt = stmt.where(TagAssignment.document_id == document_id)
        if note_id is not None:
            stmt = stmt.where(TagAssignment.note_id == note_id)
        if bookmark_id is not None:
            stmt = stmt.where(TagAssignment.bookmark_id == bookmark_id)
        return list(db.scalars(stmt.order_by(TagAssignment.created_at.desc())).all())

    def delete_tag_assignment(self, db: Session, user: User, assignment_id: UUID) -> None:
        assignment = db.get(TagAssignment, assignment_id)
        if assignment is None:
            raise not_found("Tag assignment")
        if assignment.user_id != user.id:
            raise forbidden()
        db.delete(assignment)
        db.commit()

    def get_reading_status(self, db: Session, user: User, document_id: UUID) -> ReadingStatus:
        document = db.get(Document, document_id)
        if document is None:
            raise not_found("Document")
        if document.user_id != user.id:
            raise forbidden()
        status = db.scalar(
            select(ReadingStatus).where(
                ReadingStatus.user_id == user.id, ReadingStatus.document_id == document_id
            )
        )
        if status is None:
            status = ReadingStatus(user_id=user.id, document_id=document_id)
            db.add(status)
            db.commit()
            db.refresh(status)
        return status

    def update_reading_status(
        self, db: Session, user: User, document_id: UUID, payload: ReadingStatusUpdate
    ) -> ReadingStatus:
        status = self.get_reading_status(db, user, document_id)
        status.status = payload.status
        status.progress_percent = payload.progress_percent
        self.log_activity(
            db,
            user,
            ActivityType.reading_status_updated,
            f"Updated reading status to {payload.status.value}",
            project_id=status.document.project_id,
            document_id=document_id,
        )
        db.commit()
        db.refresh(status)
        return status

    def list_activity(
        self, db: Session, user: User, project_id: UUID | None = None, limit: int = 20
    ) -> list[ActivityLog]:
        stmt = select(ActivityLog).where(ActivityLog.user_id == user.id)
        if project_id is not None:
            stmt = stmt.where(ActivityLog.project_id == project_id)
        return list(db.scalars(stmt.order_by(ActivityLog.created_at.desc()).limit(limit)).all())

    def get_project_dashboard(self, db: Session, user: User, project_id: UUID) -> ProjectDashboardSummary:
        project_service.get_project(db, user, project_id)
        total_documents = db.scalar(
            select(func.count()).select_from(Document).where(Document.project_id == project_id, Document.user_id == user.id)
        ) or 0
        ai_generated_summaries = db.scalar(
            select(func.count())
            .select_from(DocumentKnowledge)
            .join(Document, DocumentKnowledge.document_id == Document.id)
            .where(Document.project_id == project_id, Document.user_id == user.id)
        ) or 0
        notes_count = db.scalar(
            select(func.count()).select_from(WorkspaceNote).where(
                WorkspaceNote.user_id == user.id, WorkspaceNote.project_id == project_id
            )
        ) or 0
        bookmarks_count = db.scalar(
            select(func.count()).select_from(Bookmark).where(
                Bookmark.user_id == user.id, Bookmark.project_id == project_id
            )
        ) or 0
        tags_count = db.scalar(
            select(func.count()).select_from(TagAssignment).where(
                TagAssignment.user_id == user.id, TagAssignment.project_id == project_id
            )
        ) or 0
        imported_papers = db.scalar(
            select(func.count()).select_from(Bookmark).where(
                Bookmark.user_id == user.id,
                Bookmark.project_id == project_id,
                Bookmark.target_type == "discovery_result",
            )
        ) or 0
        reading_completed = db.scalar(
            select(func.count())
            .select_from(ReadingStatus)
            .join(Document, ReadingStatus.document_id == Document.id)
            .where(
                ReadingStatus.user_id == user.id,
                Document.project_id == project_id,
                ReadingStatus.status == ReadingState.completed,
            )
        ) or 0
        reading_in_progress = db.scalar(
            select(func.count())
            .select_from(ReadingStatus)
            .join(Document, ReadingStatus.document_id == Document.id)
            .where(
                ReadingStatus.user_id == user.id,
                Document.project_id == project_id,
                ReadingStatus.status == ReadingState.reading,
            )
        ) or 0
        recent_activity = self.list_activity(db, user, project_id=project_id, limit=8)
        top_tags = [
            row[0]
            for row in db.execute(
                select(Tag.name)
                .join(TagAssignment, TagAssignment.tag_id == Tag.id)
                .where(TagAssignment.user_id == user.id, TagAssignment.project_id == project_id)
                .group_by(Tag.name)
                .order_by(func.count(TagAssignment.id).desc(), Tag.name.asc())
                .limit(6)
            ).all()
        ]
        return ProjectDashboardSummary(
            project_id=project_id,
            total_documents=total_documents,
            ai_generated_summaries=ai_generated_summaries,
            notes_count=notes_count,
            bookmarks_count=bookmarks_count,
            tags_count=tags_count,
            imported_papers=imported_papers,
            reading_completed=reading_completed,
            reading_in_progress=reading_in_progress,
            recent_activity=recent_activity,
            top_tags=top_tags,
        )

    def global_search(self, db: Session, user: User, query: str, limit: int = 50) -> GlobalSearchResponse:
        pattern = f"%{query}%"
        results: list[GlobalSearchResult] = []

        for project in db.scalars(
            select(ResearchProject)
            .where(
                ResearchProject.user_id == user.id,
                or_(ResearchProject.name.ilike(pattern), ResearchProject.description.ilike(pattern)),
            )
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="project",
                    entity_id=str(project.id),
                    title=project.name,
                    subtitle=project.description,
                    project_id=project.id,
                )
            )

        for document in db.scalars(
            select(Document)
            .where(
                Document.user_id == user.id,
                or_(Document.title.ilike(pattern), Document.original_filename.ilike(pattern)),
            )
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="document",
                    entity_id=str(document.id),
                    title=document.title,
                    subtitle=document.original_filename,
                    project_id=document.project_id,
                    document_id=document.id,
                )
            )

        for note in db.scalars(
            select(WorkspaceNote)
            .where(
                WorkspaceNote.user_id == user.id,
                or_(WorkspaceNote.title.ilike(pattern), WorkspaceNote.content.ilike(pattern)),
            )
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="note",
                    entity_id=str(note.id),
                    title=note.title,
                    subtitle=note.content[:140],
                    project_id=note.project_id,
                    document_id=note.document_id,
                )
            )

        for bookmark in db.scalars(
            select(Bookmark)
            .where(
                Bookmark.user_id == user.id,
                or_(Bookmark.title.ilike(pattern), Bookmark.summary.ilike(pattern)),
            )
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="bookmark",
                    entity_id=str(bookmark.id),
                    title=bookmark.title,
                    subtitle=bookmark.summary,
                    project_id=bookmark.project_id,
                    document_id=bookmark.document_id,
                )
            )

        for tag in db.scalars(
            select(Tag).where(Tag.user_id == user.id, Tag.name.ilike(pattern)).limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="tag",
                    entity_id=str(tag.id),
                    title=tag.name,
                    subtitle="Custom tag",
                )
            )

        for message in db.scalars(
            select(ChatMessage)
            .join(ChatMessage.session)
            .where(ChatMessage.content.ilike(pattern), ChatMessage.session.has(user_id=user.id))
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="ai_response",
                    entity_id=str(message.id),
                    title=message.content[:80],
                    subtitle=message.action.value if hasattr(message.action, "value") else str(message.action),
                )
            )

        for discovery in db.scalars(
            select(DiscoverySearch)
            .where(DiscoverySearch.user_id == user.id, DiscoverySearch.topic.ilike(pattern))
            .limit(limit)
        ).all():
            results.append(
                GlobalSearchResult(
                    entity_type="discovery_result",
                    entity_id=str(discovery.id),
                    title=discovery.topic,
                    subtitle=f"{len(discovery.results or [])} saved results",
                )
            )

        return GlobalSearchResponse(query=query, results=results[:limit])

    def export_notes(self, db: Session, user: User, project_id: UUID) -> StreamingResponse:
        notes = self.list_notes(db, user, project_id=project_id)
        parts = [f"# Project Notes Export\nGenerated: {datetime.now(UTC).isoformat()}\n"]
        for note in notes:
            parts.append(f"\n## {note.title}\n\n{note.content}\n")
        buffer = BytesIO("".join(parts).encode("utf-8"))
        return StreamingResponse(
            buffer,
            media_type="text/markdown; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="project-{project_id}-notes.md"'},
        )

    def export_bookmarks(self, db: Session, user: User) -> list[dict]:
        return [
            {
                "id": str(bookmark.id),
                "target_type": bookmark.target_type.value,
                "target_id": bookmark.target_id,
                "title": bookmark.title,
                "summary": bookmark.summary,
                "url": bookmark.url,
                "created_at": bookmark.created_at.isoformat(),
                "snapshot": bookmark.snapshot,
            }
            for bookmark in self.list_bookmarks(db, user)
        ]

    def export_project_metadata(self, db: Session, user: User, project_id: UUID) -> dict:
        project = project_service.get_project(db, user, project_id)
        dashboard = self.get_project_dashboard(db, user, project_id)
        return {
            "project": {
                "id": str(project.id),
                "name": project.name,
                "description": project.description,
                "status": project.status.value,
                "created_at": project.created_at.isoformat(),
                "updated_at": project.updated_at.isoformat(),
            },
            "dashboard": dashboard.model_dump(mode="json"),
        }


workspace_service = WorkspaceService()
