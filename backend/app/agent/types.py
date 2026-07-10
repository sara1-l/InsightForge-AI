import enum


class ResearchMode(str, enum.Enum):
    quick_answer = "quick_answer"
    deep_research = "deep_research"
    literature_review = "literature_review"
    survey_mode = "survey_mode"
    compare_mode = "compare_mode"
    learning_mode = "learning_mode"
    beginner_mode = "beginner_mode"


class AgentStatus(str, enum.Enum):
    pending = "pending"
    planning = "planning"
    executing = "executing"
    completed = "completed"
    failed = "failed"
    cancelled = "cancelled"


class StepStatus(str, enum.Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"
    skipped = "skipped"


class ToolName(str, enum.Enum):
    discovery_search = "discovery_search"
    semantic_search = "semantic_search"
    document_retrieval = "document_retrieval"
    rag_answer = "rag_answer"
    knowledge_base = "knowledge_base"
    compare_documents = "compare_documents"
    analyze_gaps = "analyze_gaps"
    generate_synthesis = "generate_synthesis"
    generate_recommendations = "generate_recommendations"
    generate_report = "generate_report"
    create_note = "create_note"


MODE_DEFAULT_TOOLS: dict[ResearchMode, list[ToolName]] = {
    ResearchMode.quick_answer: [ToolName.semantic_search, ToolName.rag_answer],
    ResearchMode.deep_research: [
        ToolName.discovery_search,
        ToolName.semantic_search,
        ToolName.knowledge_base,
        ToolName.analyze_gaps,
        ToolName.generate_synthesis,
        ToolName.generate_recommendations,
    ],
    ResearchMode.literature_review: [
        ToolName.knowledge_base,
        ToolName.semantic_search,
        ToolName.compare_documents,
        ToolName.analyze_gaps,
        ToolName.generate_report,
    ],
    ResearchMode.survey_mode: [
        ToolName.discovery_search,
        ToolName.knowledge_base,
        ToolName.generate_synthesis,
    ],
    ResearchMode.compare_mode: [
        ToolName.knowledge_base,
        ToolName.compare_documents,
        ToolName.rag_answer,
    ],
    ResearchMode.learning_mode: [
        ToolName.knowledge_base,
        ToolName.rag_answer,
        ToolName.generate_recommendations,
    ],
    ResearchMode.beginner_mode: [
        ToolName.semantic_search,
        ToolName.rag_answer,
    ],
}
