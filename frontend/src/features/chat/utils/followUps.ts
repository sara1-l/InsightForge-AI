export function generateFollowUpQuestions(content: string, userQuestion?: string): string[] {
  const lower = content.toLowerCase();
  const suggestions: string[] = [];

  if (lower.includes("method") || lower.includes("approach")) {
    suggestions.push("What are the limitations of this methodology?");
  }
  if (lower.includes("finding") || lower.includes("result")) {
    suggestions.push("Which findings are best supported by the sources?");
  }
  if (lower.includes("future") || lower.includes("recommend")) {
    suggestions.push("What should I research next based on this?");
  }
  if (lower.includes("number") || lower.includes("%") || lower.includes("metric")) {
    suggestions.push("Break down the most important numbers.");
  }

  suggestions.push(
    "Summarize this in 3 bullet points.",
    "What contradicts this across the documents?",
    "What should I verify in the original sources?"
  );

  if (userQuestion) {
    suggestions.push(`Go deeper on: ${userQuestion.slice(0, 80)}`);
  }

  return [...new Set(suggestions)].slice(0, 4);
}
