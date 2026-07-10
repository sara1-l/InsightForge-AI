import type { DiscoveryDocumentType } from "@/types/discovery";

export function formatDocType(type: DiscoveryDocumentType | string) {
  return type.replace(/_/g, " ");
}

export function formatSource(source: string) {
  return source.replace(/_/g, " ");
}

export function formatAuthors(authors: string[], max = 3) {
  if (authors.length === 0) return null;
  const shown = authors.slice(0, max).join(", ");
  return authors.length > max ? `${shown} +${authors.length - max}` : shown;
}

export function trustVariant(score: number): "success" | "accent" | "outline" {
  const pct = Math.round(score * 100);
  if (pct >= 85) return "success";
  if (pct >= 70) return "accent";
  return "outline";
}
