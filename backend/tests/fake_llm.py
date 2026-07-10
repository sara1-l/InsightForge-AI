from pydantic import BaseModel

from app.analysis.llm_schemas import (
    GapAnalysisLLMSchema,
    GapItemLLMSchema,
    RecommendationLLMSchema,
    RecommendationsLLMSchema,
    SynthesisLLMSchema,
)
from app.chat.prompts import EVIDENCE_NOT_FOUND
from app.llm.types import LLMResponse
from app.reports.llm_schemas import GeneratedReportLLM, ReportSectionLLM
from app.reports.types import sections_for_report_type
from app.schemas.knowledge import ExtractedKnowledgeSchema, KnowledgeDocumentType


class FakeLLMProvider:
    provider_name = "fake"
    model_name = "fake-model"

    def generate_response(self, system_prompt: str, user_prompt: str) -> LLMResponse:
        content = self._generate_text(user_prompt)
        return LLMResponse(
            content=content,
            provider=self.provider_name,
            model=self.model_name,
            input_tokens=max(1, len(system_prompt + user_prompt) // 4),
            output_tokens=max(1, len(content) // 4),
            total_tokens=max(1, len(system_prompt + user_prompt + content) // 4),
            estimated_cost_usd=0.000123,
            latency_ms=12.5,
        )

    def generate_structured_response(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: type[BaseModel],
    ) -> BaseModel:
        if response_model is ExtractedKnowledgeSchema:
            return self._extract_knowledge(user_prompt)
        if response_model is SynthesisLLMSchema:
            return self._synthesis_response(user_prompt)
        if response_model is GapAnalysisLLMSchema:
            return self._gap_analysis_response(user_prompt)
        if response_model is RecommendationsLLMSchema:
            return self._recommendations_response(user_prompt)
        if response_model is GeneratedReportLLM:
            return self._generated_report_response(user_prompt, system_prompt)
        from app.agent.llm_schemas import AgentFinalOutputLLM, AgentPlanLLM

        if response_model is AgentPlanLLM:
            return self._agent_plan_response(user_prompt, system_prompt)
        if response_model is AgentFinalOutputLLM:
            return self._agent_final_output_response(user_prompt)
        from app.services.discovery_service import DiscoveryOverviewLLM, RelatedTopicsLLM

        if response_model is DiscoveryOverviewLLM:
            return DiscoveryOverviewLLM(
                topic_overview="Overview of discovered research resources for the topic.",
                popular_research_areas=["Machine learning applications", "Clinical validation"],
                important_technologies=["Transformers", "Computer vision"],
                key_researchers=["Leading authors from search results"],
                emerging_trends=["Multimodal models", "Edge deployment"],
                suggested_reading_order=["Start with survey papers", "Then method papers"],
            )
        if response_model is RelatedTopicsLLM:
            return RelatedTopicsLLM(
                related=["Deep learning", "Medical imaging"],
                prerequisites=["Statistics", "Linear algebra"],
                advanced=["Federated learning"],
                topic_chain=[
                    {"topic": "Healthcare AI", "level": "current"},
                    {"topic": "Medical imaging", "level": "subfield"},
                ],
            )
        return response_model.model_validate({"answer": self._generate_text(user_prompt)})

    def _extract_knowledge(self, user_prompt: str) -> ExtractedKnowledgeSchema:
        lower = user_prompt.lower()
        if "annual revenue" in lower or "business report" in lower:
            return ExtractedKnowledgeSchema(
                main_topic="Quarterly business performance",
                document_type=KnowledgeDocumentType.business_report,
                problem_statement="Assess company growth and market risks.",
                key_findings=["Revenue increased year over year"],
                results="Revenue reached $12M with 18% growth.",
                keywords=["revenue", "growth", "risk"],
                type_specific={
                    "revenue": "$12M annual revenue",
                    "growth": "18% year-over-year growth",
                    "risks": ["Supply chain disruption", "Regulatory changes"],
                },
            )
        if "microservices architecture" in lower or "api gateway" in lower:
            return ExtractedKnowledgeSchema(
                main_topic="Platform architecture overview",
                document_type=KnowledgeDocumentType.technical_documentation,
                methodology="Service-oriented deployment with gateway routing.",
                technologies_used=["Kubernetes", "API Gateway", "PostgreSQL"],
                key_findings=["Gateway centralizes authentication"],
                type_specific={
                    "architecture": "Microservices behind an API gateway",
                    "components": ["Auth service", "Document service", "Search service"],
                    "workflow": "Client -> Gateway -> Service -> Database",
                },
            )
        if "photosynthesis" in lower or "study notes" in lower:
            return ExtractedKnowledgeSchema(
                main_topic="Biology fundamentals",
                document_type=KnowledgeDocumentType.study_notes,
                key_findings=["Photosynthesis converts light to chemical energy"],
                keywords=["photosynthesis", "chlorophyll", "ATP"],
                type_specific={
                    "topics": ["Photosynthesis", "Cellular respiration"],
                    "definitions": ["Photosynthesis: light-driven glucose synthesis"],
                    "important_concepts": ["Chlorophyll absorbs light energy"],
                },
            )
        return ExtractedKnowledgeSchema(
            main_topic="Coastal monitoring research",
            document_type=KnowledgeDocumentType.research_paper,
            problem_statement="Evaluate coastal monitoring system effectiveness.",
            objectives=["Measure detection accuracy", "Reduce false positives"],
            methodology="Mixed-methods research using field surveys and computer vision.",
            dataset_used="1,200 annotated images collected over six months.",
            algorithms_mentioned=["YOLO", "Faster R-CNN"],
            key_findings=["Improved detection accuracy", "Lower false positives"],
            results="The results show improved detection accuracy and lower false positives.",
            limitations=["Limited geographic coverage"],
            future_work=["Expand dataset to additional coastlines"],
            keywords=["coastal monitoring", "computer vision"],
            named_entities=[{"name": "Coastal Monitoring Lab", "type": "organization"}],
        )

    def _synthesis_response(self, user_prompt: str) -> SynthesisLLMSchema:
        return SynthesisLLMSchema(
            executive_summary="The project documents collectively address coastal monitoring and healthcare AI themes.",
            key_findings=[
                "Improved detection accuracy across monitoring studies",
                "Healthcare AI papers emphasize diagnostic support",
            ],
            consensus=["Computer vision is widely used"],
            disagreements=["Dataset sizes vary significantly between papers"],
            important_numbers=["1,200 annotated images", "18% growth"],
            overall_conclusion="The corpus supports continued research in applied AI monitoring systems.",
            confidence="high",
        )

    def _gap_analysis_response(self, user_prompt: str) -> GapAnalysisLLMSchema:
        gap = GapItemLLMSchema(
            topic="Real-world clinical validation",
            description="Limited discussion of clinical deployment across documents.",
            gap_type="missing_topic",
            supporting_documents=["Research Paper"],
            evidence_excerpt="Documents focus on lab evaluation.",
        )
        return GapAnalysisLLMSchema(
            missing_topics=[gap],
            weakly_studied_areas=[],
            contradictory_findings=[],
            future_opportunities=[
                GapItemLLMSchema(
                    topic="Multi-site validation",
                    description="Future work could expand geographic coverage.",
                    gap_type="opportunity",
                    supporting_documents=["Research Paper"],
                )
            ],
            confidence="medium",
        )

    def _agent_plan_response(self, user_prompt: str, system_prompt: str):
        from app.agent.llm_schemas import AgentPlanLLM, PlanStepLLM
        from app.agent.types import MODE_DEFAULT_TOOLS, ResearchMode

        mode = ResearchMode.deep_research
        for candidate in ResearchMode:
            if candidate.value in user_prompt:
                mode = candidate
                break

        tools = MODE_DEFAULT_TOOLS.get(mode, MODE_DEFAULT_TOOLS[ResearchMode.deep_research])
        steps = [
            PlanStepLLM(
                step_number=i + 1,
                title=tool.value.replace("_", " ").title(),
                tool_name=tool.value,
                description=f"Execute {tool.value} for the research goal",
                rationale="Planned step for autonomous research",
            )
            for i, tool in enumerate(tools)
        ]
        return AgentPlanLLM(
            goal_summary="Research goal from user input",
            steps=steps,
            expected_outputs=["Evidence", "Analysis", "Recommendations"],
        )

    def _agent_final_output_response(self, user_prompt: str):
        from app.agent.llm_schemas import AgentFinalOutputLLM

        return AgentFinalOutputLLM(
            summary="The agent synthesized findings across coastal monitoring and healthcare AI documents.",
            key_findings=[
                "Computer vision is widely applied across documents",
                "Dataset sizes vary between studies",
            ],
            retrieved_facts=["Coastal Paper reports improved detection accuracy"],
            ai_interpretation=["Documents complement each other across domains"],
            suggestions=["Expand cross-site validation studies"],
            documents_referenced=["Coastal Paper", "Healthcare Paper"],
            tools_used_summary=["semantic_search", "rag_answer"],
            confidence="high",
        )

    def _generated_report_response(
        self, user_prompt: str, system_prompt: str
    ) -> GeneratedReportLLM:
        from app.reports.types import ReportType

        report_type = ReportType.literature_review
        for candidate in ReportType:
            if candidate.value in system_prompt:
                report_type = candidate
                break

        sections: list[ReportSectionLLM] = []
        for section_id in sections_for_report_type(report_type):
            sections.append(
                ReportSectionLLM(
                    section_id=section_id,
                    title=section_id.replace("_", " ").title(),
                    content=(
                        f"Synthesized content for {section_id}. "
                        "[Doc: Coastal Paper] and [Doc: Healthcare Paper] support this theme."
                    ),
                    cited_documents=["Coastal Paper", "Healthcare Paper"],
                )
            )
        return GeneratedReportLLM(
            title="Synthesized Research Report",
            abstract="This report synthesizes coastal monitoring and healthcare AI themes across project documents.",
            sections=sections,
            confidence="high",
            synthesis_notes="Documents show complementary AI application domains.",
        )

    def _recommendations_response(self, user_prompt: str) -> RecommendationsLLMSchema:
        rec = RecommendationLLMSchema(
            title="Expand cross-site datasets",
            description="Collect multi-coastline data to improve generalization.",
            category="future_research",
            rationale="Documents note limited geographic coverage.",
            supporting_documents=["Research Paper"],
            confidence="medium",
        )
        return RecommendationsLLMSchema(
            future_research_directions=[rec],
            suggested_experiments=[
                RecommendationLLMSchema(
                    title="Compare YOLO vs Faster R-CNN",
                    description="Benchmark algorithms mentioned across papers.",
                    category="experiment",
                    rationale="Multiple algorithms appear in the corpus.",
                    supporting_documents=["Research Paper"],
                )
            ],
            related_topics=[],
            recommended_papers=[],
            learning_roadmap=[rec],
            confidence="medium",
        )

    def _generate_text(self, user_prompt: str) -> str:
        lower_prompt = user_prompt.lower()
        if "retrieved context:\n(none" in lower_prompt:
            return EVIDENCE_NOT_FOUND
        if any(
            term in lower_prompt
            for term in ("black hole physics", "quantum entanglement theory", "unsupported topic")
        ):
            return EVIDENCE_NOT_FOUND
        if "methodology" in lower_prompt:
            return "The study applied a mixed-methods research methodology using field surveys."
        if "results" in lower_prompt and "user question" in lower_prompt:
            return "The results show improved detection accuracy and lower false positives."
        if "insightforge llm ok" in lower_prompt:
            return "InsightForge LLM OK"
        return "Based on the retrieved document context, the uploaded materials support this answer."
