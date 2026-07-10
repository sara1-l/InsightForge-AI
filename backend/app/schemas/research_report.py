from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field

from app.reports.types import CitationStyle, ReportStatus, ReportType, WritingStyle


class ReportSectionRead(BaseModel):
    section_id: str
    title: str
    content: str
    cited_documents: list[str] = Field(default_factory=list)
    disagreement_note: str | None = None


class ReportReferenceRead(BaseModel):
    key: str
    document_id: str
    document_title: str
    formatted: str


class ReportContentRead(BaseModel):
    title: str
    abstract: str | None = None
    sections: list[ReportSectionRead] = Field(default_factory=list)
    references: list[ReportReferenceRead] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class GenerateReportRequest(BaseModel):
    report_type: ReportType
    citation_style: CitationStyle = CitationStyle.ieee
    writing_style: WritingStyle = WritingStyle.academic
    document_ids: list[UUID] | None = None
    title: str | None = None
    custom_instructions: str | None = None


class RegenerateReportRequest(BaseModel):
    citation_style: CitationStyle | None = None
    writing_style: WritingStyle | None = None
    custom_instructions: str | None = None


class UpdateReportContentRequest(BaseModel):
    title: str | None = None
    abstract: str | None = None
    sections: list[ReportSectionRead] | None = None


class ReportVersionRead(BaseModel):
    id: UUID
    version_number: int
    content: ReportContentRead
    edited_content: ReportContentRead | None = None
    quality_report: dict[str, Any] | None = None
    generation_notes: str | None = None
    created_at: datetime


class ResearchReportRead(BaseModel):
    id: UUID
    project_id: UUID
    report_type: ReportType
    citation_style: CitationStyle
    writing_style: WritingStyle
    title: str
    document_ids: list[UUID] | None
    status: ReportStatus
    error_message: str | None
    current_version_number: int
    current_version: ReportVersionRead | None = None
    created_at: datetime
    updated_at: datetime


class ResearchReportListItem(BaseModel):
    id: UUID
    project_id: UUID
    report_type: ReportType
    title: str
    status: ReportStatus
    current_version_number: int
    created_at: datetime
    updated_at: datetime


class ResearchReportListResponse(BaseModel):
    items: list[ResearchReportListItem]
    total: int
