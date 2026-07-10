from dataclasses import dataclass, field
from typing import Any, Callable
from uuid import UUID

from sqlalchemy.orm import Session

from app.agent.memory import AgentMemory
from app.agent.types import ResearchMode, ToolName
from app.models.user import User


@dataclass
class ToolResult:
    success: bool
    summary: str
    data: dict[str, Any] = field(default_factory=dict)
    documents_used: list[str] = field(default_factory=list)
    progress_message: str = ""
    artifact_type: str | None = None
    artifact_id: str | None = None


@dataclass
class AgentContext:
    db: Session
    user: User
    project_id: UUID
    session_id: UUID
    goal: str
    research_mode: ResearchMode
    memory: AgentMemory
    document_ids: list[UUID] | None = None
    step_outputs: list[dict[str, Any]] = field(default_factory=list)


ToolHandler = Callable[[AgentContext, dict[str, Any]], ToolResult]


@dataclass
class RegisteredTool:
    name: ToolName
    description: str
    handler: ToolHandler


class ToolRegistry:
    def __init__(self) -> None:
        self._tools: dict[str, RegisteredTool] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name.value] = tool

    def get(self, name: str) -> RegisteredTool:
        if name not in self._tools:
            raise KeyError(f"Unknown tool: {name}")
        return self._tools[name]

    def list_tools(self) -> list[RegisteredTool]:
        return list(self._tools.values())

    def catalog_text(self) -> str:
        return "\n".join(f"- {t.name.value}: {t.description}" for t in self._tools.values())

    def execute(self, name: str, context: AgentContext, params: dict[str, Any] | None = None) -> ToolResult:
        tool = self.get(name)
        return tool.handler(context, params or {})


tool_registry = ToolRegistry()
