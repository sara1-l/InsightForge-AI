import { FileText, Hash, ListTree, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";
import type { ReportSection } from "@/types/reports";
import { slugifyHeading } from "../utils/reportContent";

interface ReportOutlineProps {
  sections: ReportSection[];
  activeSectionId: string | null;
  onSelect: (sectionId: string) => void;
  hasAbstract: boolean;
  hasReferences: boolean;
  open?: boolean;
  onClose?: () => void;
  variant?: "drawer" | "inline";
}

export function ReportOutline({
  sections,
  activeSectionId,
  onSelect,
  hasAbstract,
  hasReferences,
  open = true,
  onClose,
  variant = "drawer",
}: ReportOutlineProps) {
  const content = (
    <>
      <div className="mb-3 flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <ListTree className="h-4 w-4 text-secondary" />
          <p className="text-sm font-semibold tracking-tight text-foreground">Outline</p>
        </div>
        {variant === "drawer" && onClose && (
          <Button variant="ghost" size="icon-sm" onClick={onClose} aria-label="Close outline">
            <X className="h-4 w-4" />
          </Button>
        )}
      </div>
      <nav className="space-y-0.5">
        {hasAbstract && (
          <OutlineItem
            label="Abstract"
            active={activeSectionId === "__abstract__"}
            onClick={() => {
              onSelect("__abstract__");
              onClose?.();
            }}
            icon={Hash}
          />
        )}
        {sections.map((section) => (
          <OutlineItem
            key={section.section_id}
            label={section.title}
            active={activeSectionId === section.section_id}
            onClick={() => {
              onSelect(section.section_id);
              onClose?.();
            }}
            icon={FileText}
          />
        ))}
        {hasReferences && (
          <OutlineItem
            label="References"
            active={activeSectionId === "__references__"}
            onClick={() => {
              onSelect("__references__");
              onClose?.();
            }}
            icon={Hash}
          />
        )}
      </nav>
    </>
  );

  if (variant === "inline") {
    return <aside className="p-3">{content}</aside>;
  }

  if (!open) return null;

  return (
    <>
      <button
        type="button"
        className="absolute inset-0 z-20 bg-primary/20 backdrop-blur-[1px]"
        aria-label="Close outline"
        onClick={onClose}
      />
      <aside className="absolute inset-y-0 left-0 z-30 flex w-[min(18rem,85%)] flex-col border-r border-border/60 bg-white/95 p-4 shadow-[var(--shadow-md)] backdrop-blur-md">
        <div className="min-h-0 flex-1 overflow-y-auto">{content}</div>
      </aside>
    </>
  );
}

function OutlineItem({
  label,
  active,
  onClick,
  icon: Icon,
}: {
  label: string;
  active: boolean;
  onClick: () => void;
  icon: typeof FileText;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      title={label}
      className={cn(
        "flex w-full items-center gap-2 rounded-[var(--radius-md)] px-2 py-1.5 text-left text-sm transition-colors",
        active
          ? "bg-primary/10 font-medium text-primary"
          : "text-muted-foreground hover:bg-muted/60 hover:text-foreground"
      )}
    >
      <Icon className="h-3.5 w-3.5 shrink-0 opacity-60" />
      <span className="truncate">{label}</span>
      <span className="sr-only">{slugifyHeading(label)}</span>
    </button>
  );
}
