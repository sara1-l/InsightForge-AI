import type { ReportContent, ReportSection } from "@/types/reports";

export function effectiveSections(
  content: { sections: ReportSection[] } | undefined,
  edited: { sections: ReportSection[] } | null | undefined
): ReportSection[] {
  if (!content) return [];
  const merged = new Map(content.sections.map((section) => [section.section_id, section]));
  for (const section of edited?.sections ?? []) {
    merged.set(section.section_id, section);
  }
  return Array.from(merged.values());
}

export function slugifyHeading(title: string) {
  return title
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/(^-|-$)/g, "");
}

export function buildDocumentMarkdown(
  title: string,
  abstract: string,
  sections: ReportSection[],
  references: ReportContent["references"]
) {
  const parts = [`# ${title}`, ""];
  if (abstract.trim()) {
    parts.push("## Abstract", "", abstract.trim(), "");
  }
  for (const section of sections) {
    parts.push(`## ${section.title}`, "", section.content.trim(), "");
    if (section.disagreement_note) {
      parts.push(`> **Note:** ${section.disagreement_note}`, "");
    }
  }
  if (references.length > 0) {
    parts.push("## References", "");
    for (const ref of references) {
      parts.push(`- ${ref.formatted}`);
    }
  }
  return parts.join("\n");
}

export function resolveDocumentTitle(
  documentId: string,
  references: ReportContent["references"]
) {
  return references.find((ref) => ref.document_id === documentId)?.document_title ?? documentId;
}
