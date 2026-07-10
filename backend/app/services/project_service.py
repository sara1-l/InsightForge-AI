from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import forbidden, not_found
from app.models.research_project import ResearchProject
from app.models.user import User
from app.models.workspace import ActivityType
from app.schemas.research_project import ResearchProjectCreate, ResearchProjectUpdate
from app.storage.local import storage


class ProjectService:
    def list_projects(self, db: Session, user: User, skip: int = 0, limit: int = 100) -> tuple[list[ResearchProject], int]:
        base_filter = ResearchProject.user_id == user.id
        total = db.scalar(
            select(func.count()).select_from(ResearchProject).where(base_filter)
        ) or 0
        items = list(
            db.scalars(
                select(ResearchProject)
                .where(base_filter)
                .order_by(ResearchProject.updated_at.desc())
                .offset(skip)
                .limit(limit)
            ).all()
        )
        return items, total

    def get_project(self, db: Session, user: User, project_id: UUID) -> ResearchProject:
        project = db.get(ResearchProject, project_id)
        if project is None:
            raise not_found("Project")
        if project.user_id != user.id:
            raise forbidden()
        return project

    def create_project(self, db: Session, user: User, data: ResearchProjectCreate) -> ResearchProject:
        project = ResearchProject(
            user_id=user.id,
            name=data.name,
            description=data.description,
        )
        db.add(project)
        from app.services.workspace_service import workspace_service

        workspace_service.log_activity(
            db,
            user,
            ActivityType.project_created,
            f"Created project: {data.name}",
            project_id=project.id,
        )
        db.commit()
        db.refresh(project)
        return project

    def update_project(
        self, db: Session, user: User, project_id: UUID, data: ResearchProjectUpdate
    ) -> ResearchProject:
        project = self.get_project(db, user, project_id)
        if data.name is not None:
            project.name = data.name
        if data.description is not None:
            project.description = data.description
        if data.status is not None:
            project.status = data.status
        db.commit()
        db.refresh(project)
        return project

    def delete_project(self, db: Session, user: User, project_id: UUID) -> None:
        project = self.get_project(db, user, project_id)
        storage.delete_project_files(user.id, project.id)
        db.delete(project)
        db.commit()


project_service = ProjectService()
