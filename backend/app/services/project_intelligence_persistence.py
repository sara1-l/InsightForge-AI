import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.project_intelligence import IntelligenceStatus, ProjectIntelligence
from app.models.user import User
from app.schemas.project_intelligence import (
    IntelligenceStatus as IntelligenceStatusSchema,
    ProjectIntelligenceRead,
    ProjectIntelligenceSnapshot,
)
from app.services.project_intelligence_service import project_intelligence_engine
from app.services.project_service import project_service

logger = logging.getLogger(__name__)


class ProjectIntelligenceService:
    def get_intelligence(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ) -> ProjectIntelligenceRead:
        project_service.get_project(db, user, project_id)
        record = db.scalar(
            select(ProjectIntelligence).where(ProjectIntelligence.project_id == project_id)
        )
        if record is None:
            record = ProjectIntelligence(
                project_id=project_id,
                status=IntelligenceStatus.pending,
            )
            db.add(record)
            db.commit()
            db.refresh(record)
        return self._to_read_model(record)

    def analyze_project(
        self,
        db: Session,
        user: User,
        project_id: UUID,
        force: bool = False,
    ) -> ProjectIntelligenceRead:
        project_service.get_project(db, user, project_id)
        record = db.scalar(
            select(ProjectIntelligence).where(ProjectIntelligence.project_id == project_id)
        )
        if record is None:
            record = ProjectIntelligence(project_id=project_id)
            db.add(record)

        if (
            not force
            and record.status == IntelligenceStatus.completed
            and record.snapshot_data
        ):
            return self._to_read_model(record)

        record.status = IntelligenceStatus.processing
        record.error_message = None
        db.commit()

        try:
            snapshot = project_intelligence_engine.build_snapshot(db, user, project_id)
            record.snapshot_data = snapshot.model_dump(mode="json")
            record.status = IntelligenceStatus.completed
            record.error_message = None
            db.commit()
            db.refresh(record)
            return self._to_read_model(record)
        except Exception as exc:
            db.rollback()
            record = db.scalar(
                select(ProjectIntelligence).where(ProjectIntelligence.project_id == project_id)
            )
            if record is not None:
                record.status = IntelligenceStatus.failed
                record.error_message = str(exc)
                db.commit()
            logger.exception("Project intelligence analysis failed for %s", project_id)
            raise

    def get_snapshot(
        self,
        db: Session,
        user: User,
        project_id: UUID,
    ) -> ProjectIntelligenceSnapshot | None:
        record = db.scalar(
            select(ProjectIntelligence).where(ProjectIntelligence.project_id == project_id)
        )
        project_service.get_project(db, user, project_id)
        if record is None or not record.snapshot_data:
            return None
        return ProjectIntelligenceSnapshot.model_validate(record.snapshot_data)

    def _to_read_model(self, record: ProjectIntelligence) -> ProjectIntelligenceRead:
        snapshot = None
        if record.snapshot_data:
            snapshot = ProjectIntelligenceSnapshot.model_validate(record.snapshot_data)
        return ProjectIntelligenceRead(
            project_id=record.project_id,
            status=IntelligenceStatusSchema(record.status.value),
            snapshot=snapshot,
            error_message=record.error_message,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )


project_intelligence_service = ProjectIntelligenceService()
