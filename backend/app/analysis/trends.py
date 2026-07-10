from collections import Counter
from uuid import UUID

from app.analysis.knowledge_base import ProjectDocumentKnowledge, project_knowledge_base
from app.schemas.project_intelligence import (
    ComparisonFieldRow,
    ComparisonResult,
    DocumentComparisonSummary,
    EvidenceCitation,
    TrendAnalysis,
    TrendItem,
)


class ComparisonService:
    def compare(
        self,
        items: list[ProjectDocumentKnowledge],
        chunks: list[dict] | None = None,
    ) -> ComparisonResult:
        summaries = [
            DocumentComparisonSummary(
                document_id=item.document_id,
                document_title=item.document_title,
                main_topic=item.knowledge.main_topic if item.knowledge else None,
                document_type=(
                    item.knowledge.document_type.value if item.knowledge else None
                ),
            )
            for item in items
        ]

        rows: list[ComparisonFieldRow] = []
        differences: list[str] = []

        for label, field_key in project_knowledge_base.COMPARE_FIELDS:
            values: dict[str, str | None] = {}
            for item in items:
                values[item.document_title] = project_knowledge_base.field_value(
                    item.knowledge, field_key
                )
            rows.append(ComparisonFieldRow(field=label, values=values))

            non_null = {title: val for title, val in values.items() if val}
            unique_values = set(non_null.values())
            if len(unique_values) > 1:
                diff_parts = [f"{title}: {val}" for title, val in non_null.items()]
                differences.append(f"{label} differs — {' | '.join(diff_parts)}")

        citations = self._build_citations(chunks or [])

        return ComparisonResult(
            documents=summaries,
            rows=rows,
            differences=differences,
            citations=citations,
        )

    def _build_citations(self, chunks: list[dict]) -> list[EvidenceCitation]:
        citations: list[EvidenceCitation] = []
        seen: set[tuple[str, int]] = set()
        for chunk in chunks[:8]:
            key = (str(chunk["document_id"]), chunk["chunk_index"])
            if key in seen:
                continue
            seen.add(key)
            citations.append(
                EvidenceCitation(
                    document_id=chunk["document_id"],
                    document_title=chunk["document_title"],
                    chunk_index=chunk["chunk_index"],
                    excerpt=chunk["chunk_text"][:280],
                    similarity_score=chunk["similarity_score"],
                )
            )
        return citations


class TrendAnalysisService:
    def analyze(self, items: list[ProjectDocumentKnowledge]) -> TrendAnalysis:
        topics = self._count_keywords(items)
        algorithms = self._count_field_list(items, "algorithms_mentioned")
        technologies = self._count_field_list(items, "technologies_used")
        datasets = self._count_datasets(items)
        limitations = self._count_field_list(items, "limitations")
        emerging = self._emerging_areas(items)

        return TrendAnalysis(
            common_topics=topics[:10],
            algorithms=algorithms[:10],
            technologies=technologies[:10],
            datasets=datasets[:10],
            limitations=limitations[:10],
            emerging_areas=emerging[:8],
        )

    def top_technologies(self, trends: TrendAnalysis) -> list[TrendItem]:
        return trends.technologies[:8]

    def top_algorithms(self, trends: TrendAnalysis) -> list[TrendItem]:
        return trends.algorithms[:8]

    def top_concepts(self, items: list[ProjectDocumentKnowledge]) -> list[TrendItem]:
        entities: Counter[str] = Counter()
        doc_map: dict[str, set[str]] = {}

        for item in items:
            if not item.knowledge:
                continue
            for entity in item.knowledge.named_entities or []:
                name = entity.name.strip()
                if not name:
                    continue
                entities[name.lower()] += 1
                doc_map.setdefault(name.lower(), set()).add(item.document_title)

        return [
            TrendItem(
                name=name.title(),
                count=count,
                document_titles=sorted(doc_map.get(name, [])),
            )
            for name, count in entities.most_common(10)
        ]

    def _count_keywords(self, items: list[ProjectDocumentKnowledge]) -> list[TrendItem]:
        counter: Counter[str] = Counter()
        doc_map: dict[str, set[str]] = {}

        for item in items:
            if not item.knowledge:
                continue
            for keyword in item.knowledge.keywords or []:
                key = keyword.strip().lower()
                if not key:
                    continue
                counter[key] += 1
                doc_map.setdefault(key, set()).add(item.document_title)
            if item.knowledge.main_topic:
                key = item.knowledge.main_topic.strip().lower()
                counter[key] += 1
                doc_map.setdefault(key, set()).add(item.document_title)

        return self._to_trend_items(counter, doc_map)

    def _count_field_list(
        self, items: list[ProjectDocumentKnowledge], field: str
    ) -> list[TrendItem]:
        counter: Counter[str] = Counter()
        doc_map: dict[str, set[str]] = {}

        for item in items:
            if not item.knowledge:
                continue
            values = getattr(item.knowledge, field, None) or []
            for value in values:
                key = str(value).strip().lower()
                if not key:
                    continue
                counter[key] += 1
                doc_map.setdefault(key, set()).add(item.document_title)

        return self._to_trend_items(counter, doc_map)

    def _count_datasets(self, items: list[ProjectDocumentKnowledge]) -> list[TrendItem]:
        counter: Counter[str] = Counter()
        doc_map: dict[str, set[str]] = {}

        for item in items:
            if not item.knowledge or not item.knowledge.dataset_used:
                continue
            key = item.knowledge.dataset_used.strip().lower()
            counter[key] += 1
            doc_map.setdefault(key, set()).add(item.document_title)

        return self._to_trend_items(counter, doc_map)

    def _emerging_areas(self, items: list[ProjectDocumentKnowledge]) -> list[TrendItem]:
        counter: Counter[str] = Counter()
        doc_map: dict[str, set[str]] = {}

        for item in items:
            if not item.knowledge:
                continue
            for area in item.knowledge.future_work or []:
                key = area.strip().lower()
                if not key:
                    continue
                counter[key] += 1
                doc_map.setdefault(key, set()).add(item.document_title)

        return self._to_trend_items(counter, doc_map)

    def _to_trend_items(
        self, counter: Counter[str], doc_map: dict[str, set[str]]
    ) -> list[TrendItem]:
        return [
            TrendItem(
                name=name.title(),
                count=count,
                document_titles=sorted(doc_map.get(name, [])),
            )
            for name, count in counter.most_common(15)
        ]


comparison_service = ComparisonService()
trend_analysis_service = TrendAnalysisService()
