import { Check, Copy } from "lucide-react";
import { useState } from "react";
import { cn } from "@/lib/utils";

export function CodeBlock({
  className,
  children,
  ...props
}: React.HTMLAttributes<HTMLPreElement>) {
  const [copied, setCopied] = useState(false);
  const code = String(children ?? "").replace(/\n$/, "");

  async function handleCopy() {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1600);
  }

  return (
    <div className="group relative my-3 overflow-hidden rounded-[var(--radius-lg)] border border-border/60 bg-primary/95 shadow-[var(--shadow-sm)]">
      <button
        type="button"
        onClick={() => void handleCopy()}
        className="absolute right-2 top-2 flex items-center gap-1 rounded-md bg-white/10 px-2 py-1 text-[0.65rem] font-medium text-white/80 opacity-0 transition-opacity group-hover:opacity-100"
      >
        {copied ? <Check className="h-3 w-3" /> : <Copy className="h-3 w-3" />}
        {copied ? "Copied" : "Copy"}
      </button>
      <pre
        className={cn("overflow-x-auto p-4 text-[0.8rem] leading-relaxed text-[#daf1de]", className)}
        {...props}
      >
        <code>{children}</code>
      </pre>
    </div>
  );
}
