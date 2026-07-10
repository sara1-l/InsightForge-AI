import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { cn } from "@/lib/utils";
import { CodeBlock } from "./CodeBlock";

interface ChatMarkdownProps {
  content: string;
  className?: string;
  isStreaming?: boolean;
}

export function ChatMarkdown({ content, className, isStreaming }: ChatMarkdownProps) {
  return (
    <div className={cn("chat-markdown text-sm leading-relaxed text-foreground", className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          pre: ({ children }) => <>{children}</>,
          code: ({ className: codeClass, children, ...props }) => {
            const isBlock = codeClass?.includes("language-");
            if (isBlock) {
              return (
                <CodeBlock className={codeClass}>
                  {String(children).replace(/\n$/, "")}
                </CodeBlock>
              );
            }
            return (
              <code
                className="rounded-md bg-muted/80 px-1.5 py-0.5 font-mono text-[0.85em] text-secondary"
                {...props}
              >
                {children}
              </code>
            );
          },
          a: ({ href, children }) => (
            <a href={href} className="font-medium text-secondary underline-offset-2 hover:underline" target="_blank" rel="noreferrer">
              {children}
            </a>
          ),
          ul: ({ children }) => <ul className="my-3 list-disc space-y-1 pl-5">{children}</ul>,
          ol: ({ children }) => <ol className="my-3 list-decimal space-y-1 pl-5">{children}</ol>,
          p: ({ children }) => <p className="my-2 last:mb-0">{children}</p>,
          h1: ({ children }) => <h3 className="mb-2 mt-4 text-lg font-semibold">{children}</h3>,
          h2: ({ children }) => <h4 className="mb-2 mt-3 text-base font-semibold">{children}</h4>,
          h3: ({ children }) => <h5 className="mb-1 mt-3 text-sm font-semibold">{children}</h5>,
          blockquote: ({ children }) => (
            <blockquote className="my-3 border-l-2 border-accent/60 pl-3 text-muted-foreground">{children}</blockquote>
          ),
          table: ({ children }) => (
            <div className="my-3 overflow-x-auto rounded-[var(--radius-md)] border border-border/60">
              <table className="w-full text-left text-xs">{children}</table>
            </div>
          ),
          th: ({ children }) => <th className="bg-muted/60 px-3 py-2 font-semibold">{children}</th>,
          td: ({ children }) => <td className="border-t border-border/50 px-3 py-2">{children}</td>,
        }}
      >
        {content}
      </ReactMarkdown>
      {isStreaming && (
        <span className="ml-0.5 inline-block h-4 w-0.5 animate-pulse rounded-full bg-accent align-middle" />
      )}
    </div>
  );
}
