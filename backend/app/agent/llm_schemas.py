from pydantic import BaseModel, Field


class PlanStepLLM(BaseModel):
    step_number: int
    title: str
    tool_name: str
    description: str
    rationale: str


class AgentPlanLLM(BaseModel):
    goal_summary: str
    steps: list[PlanStepLLM] = Field(default_factory=list)
    expected_outputs: list[str] = Field(default_factory=list)


class ToolSelectionLLM(BaseModel):
    tool_name: str
    parameters: dict[str, str] = Field(default_factory=dict)
    reason: str


class AgentFinalOutputLLM(BaseModel):
    summary: str
    key_findings: list[str] = Field(default_factory=list)
    retrieved_facts: list[str] = Field(default_factory=list)
    ai_interpretation: list[str] = Field(default_factory=list)
    suggestions: list[str] = Field(default_factory=list)
    documents_referenced: list[str] = Field(default_factory=list)
    tools_used_summary: list[str] = Field(default_factory=list)
    confidence: str = "medium"
