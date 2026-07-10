from typing import Any
from uuid import UUID


class AgentMemory:
    """Session-scoped memory persisted on agent_sessions.memory JSONB."""

    def __init__(self, data: dict[str, Any] | None = None) -> None:
        self._data = data or {
            "previous_questions": [],
            "selected_document_ids": [],
            "recent_findings": [],
            "tools_used": [],
            "preferences": {},
        }

    @property
    def data(self) -> dict[str, Any]:
        return self._data

    def add_question(self, question: str) -> None:
        questions = self._data.setdefault("previous_questions", [])
        questions.append(question)
        self._data["previous_questions"] = questions[-20:]

    def set_documents(self, document_ids: list[UUID]) -> None:
        self._data["selected_document_ids"] = [str(doc_id) for doc_id in document_ids]

    def add_finding(self, finding: str) -> None:
        findings = self._data.setdefault("recent_findings", [])
        findings.append(finding)
        self._data["recent_findings"] = findings[-30:]

    def add_tool_used(self, tool_name: str) -> None:
        tools = self._data.setdefault("tools_used", [])
        if tool_name not in tools:
            tools.append(tool_name)

    def set_preference(self, key: str, value: Any) -> None:
        prefs = self._data.setdefault("preferences", {})
        prefs[key] = value

    def summary(self) -> str:
        parts: list[str] = []
        if self._data.get("previous_questions"):
            parts.append("Recent questions: " + "; ".join(self._data["previous_questions"][-5:]))
        if self._data.get("selected_document_ids"):
            parts.append(f"Selected documents: {len(self._data['selected_document_ids'])}")
        if self._data.get("recent_findings"):
            parts.append("Findings: " + "; ".join(self._data["recent_findings"][-5:]))
        if self._data.get("tools_used"):
            parts.append("Tools used: " + ", ".join(self._data["tools_used"]))
        return "\n".join(parts) or "(empty)"

    def clear(self) -> None:
        self._data = {
            "previous_questions": [],
            "selected_document_ids": [],
            "recent_findings": [],
            "tools_used": [],
            "preferences": {},
        }
