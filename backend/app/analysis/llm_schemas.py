from pydantic import BaseModel, Field


class SynthesisLLMSchema(BaseModel):
    executive_summary: str
    key_findings: list[str] = Field(default_factory=list)
    consensus: list[str] = Field(default_factory=list)
    disagreements: list[str] = Field(default_factory=list)
    important_numbers: list[str] = Field(default_factory=list)
    overall_conclusion: str
    confidence: str = "medium"


class GapItemLLMSchema(BaseModel):
    topic: str
    description: str
    gap_type: str
    supporting_documents: list[str] = Field(default_factory=list)
    evidence_excerpt: str = ""


class GapAnalysisLLMSchema(BaseModel):
    missing_topics: list[GapItemLLMSchema] = Field(default_factory=list)
    weakly_studied_areas: list[GapItemLLMSchema] = Field(default_factory=list)
    contradictory_findings: list[GapItemLLMSchema] = Field(default_factory=list)
    future_opportunities: list[GapItemLLMSchema] = Field(default_factory=list)
    confidence: str = "medium"


class RecommendationLLMSchema(BaseModel):
    title: str
    description: str
    category: str
    rationale: str
    supporting_documents: list[str] = Field(default_factory=list)
    confidence: str = "medium"


class RecommendationsLLMSchema(BaseModel):
    future_research_directions: list[RecommendationLLMSchema] = Field(default_factory=list)
    suggested_experiments: list[RecommendationLLMSchema] = Field(default_factory=list)
    related_topics: list[RecommendationLLMSchema] = Field(default_factory=list)
    recommended_papers: list[RecommendationLLMSchema] = Field(default_factory=list)
    learning_roadmap: list[RecommendationLLMSchema] = Field(default_factory=list)
    confidence: str = "medium"
