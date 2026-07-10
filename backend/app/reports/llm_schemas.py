from pydantic import BaseModel, Field


class ReportSectionLLM(BaseModel):
    section_id: str
    title: str
    content: str
    cited_documents: list[str] = Field(default_factory=list)
    disagreement_note: str | None = None


class GeneratedReportLLM(BaseModel):
    title: str
    abstract: str | None = None
    sections: list[ReportSectionLLM] = Field(default_factory=list)
    confidence: str = "medium"
    synthesis_notes: str | None = None
