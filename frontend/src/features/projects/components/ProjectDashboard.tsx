import {
  Bookmark,
  BookOpen,
  Bot,
  CheckCircle2,
  Compass,
  FileText,
  MessageSquare,
  Search,
  Sparkles,
  StickyNote,
  Tags,
  Upload,
  FlaskConical,
  Activity,
  TrendingUp,
  ShieldCheck,
  BarChart3,
  Bug,
} from "lucide-react";
import { Link } from "react-router-dom";
import { Card, CardIcon, MiniBarChart, MiniProgressRing, Skeleton, Tag } from "@/design-system";
import { useChatHistory, useChatSessions } from "@/features/chat/hooks";
import { useDeveloperMode } from "@/features/settings/DeveloperModeProvider";
import { useProjectActivity, useProjectDashboard } from "@/features/workspace/hooks";
import { getErrorMessage } from "@/lib/api-client";
import { formatShortDate } from "@/lib/utils";
import type { ResearchProject } from "@/types/project";
import { CompactStatCard } from "./CompactStatCard";

interface ProjectDashboardProps {
  project: ResearchProject;
}

const primaryActions = [
  { to: "chat", label: "Chat", icon: MessageSquare },
  { to: "discovery", label: "Discovery", icon: Compass },
  { to: "search", label: "Search", icon: Search },
  { to: "insights", label: "Insights", icon: Sparkles },
] as const;

const secondaryActions = [
  { to: "agent", label: "Agent", icon: Bot },
  { to: "reports", label: "Reports", icon: FileText },
  { to: "analytics", label: "Analytics", icon: BarChart3 },
  { to: "explainability", label: "Explain", icon: ShieldCheck },
  { to: "retrieval-debug", label: "Retrieval", icon: FlaskConical },
] as const;

export function ProjectDashboard({ project }: ProjectDashboardProps) {
  const projectId = project.id;
  const { settings: developerSettings } = useDeveloperMode();
  const dashboardQuery = useProjectDashboard(projectId);
  const activityQuery = useProjectActivity(projectId);
  const sessionsQuery = useChatSessions(projectId);
  const latestSessionId = sessionsQuery.data?.[0]?.session_id ?? null;
  const chatHistoryQuery = useChatHistory(latestSessionId);

  const dashboard = dashboardQuery.data;
  const totalDocs = dashboard?.total_documents ?? 0;
  const readingDone = dashboard?.reading_completed ?? 0;
  const readingActive = dashboard?.reading_in_progress ?? 0;
  const notStarted = Math.max(0, totalDocs - readingDone - readingActive);
  const progressPercent = totalDocs > 0 ? Math.round((readingDone / totalDocs) * 100) : 0;

  const recentMessages = chatHistoryQuery.data?.messages.slice(-3) ?? [];
  const moreActions: Array<{ to: string; label: string; icon: typeof Bot }> = [
    ...secondaryActions.map((action) => ({
      ...action,
      to: `/projects/${projectId}/${action.to}`,
    })),
    ...(developerSettings.enabled
      ? [{ to: `/projects/${projectId}/debug-console`, label: "Debug", icon: Bug }]
      : []),
    { to: "/workspace/bookmarks", label: "Bookmarks", icon: Bookmark },
  ];

  return (
    <section className="space-y-6">
      <header className="space-y-4">
        <div className="space-y-1">
          <Link
            to="/"
            className="text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
          >
            ← Projects
          </Link>
          <h1 className="text-2xl font-semibold tracking-tight text-foreground md:text-3xl">
            {project.name}
          </h1>
          {project.description && (
            <p className="max-w-2xl text-sm text-muted-foreground">{project.description}</p>
          )}
        </div>

        <div className="space-y-2">
          <div className="flex flex-wrap gap-2">
            {primaryActions.map(({ to, label, icon: ActionIcon }) => (
              <Link
                key={to}
                to={`/projects/${projectId}/${to}`}
                className="inline-flex items-center gap-1.5 rounded-[var(--radius-md)] bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground shadow-[var(--shadow-xs)] transition-all hover:bg-primary/90 hover:shadow-[var(--shadow-sm)]"
              >
                <ActionIcon className="h-3.5 w-3.5" />
                {label}
              </Link>
            ))}
          </div>
          <div className="flex flex-wrap gap-1.5">
            {moreActions.map(({ to, label, icon: ActionIcon }) => (
              <Link
                key={to}
                to={to}
                className="inline-flex items-center gap-1.5 rounded-[var(--radius-md)] border border-border/70 bg-white/60 px-2.5 py-1 text-xs font-medium text-muted-foreground transition-all hover:border-accent/30 hover:bg-white hover:text-foreground"
              >
                <ActionIcon className="h-3 w-3" />
                {label}
              </Link>
            ))}
          </div>
        </div>
      </header>

      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4 sm:gap-3">
        {dashboardQuery.isLoading ? (
          Array.from({ length: 8 }).map((_, index) => (
            <Skeleton key={index} className="h-[3.25rem] rounded-[var(--radius-lg)]" />
          ))
        ) : (
          <>
            <CompactStatCard label="Documents" value={dashboard?.total_documents} icon={FileText} />
            <CompactStatCard label="Summaries" value={dashboard?.ai_generated_summaries} icon={Sparkles} />
            <CompactStatCard label="Notes" value={dashboard?.notes_count} icon={StickyNote} />
            <CompactStatCard label="Bookmarks" value={dashboard?.bookmarks_count} icon={Bookmark} />
            <CompactStatCard label="Tags" value={dashboard?.tags_count} icon={Tags} />
            <CompactStatCard label="Papers" value={dashboard?.imported_papers} icon={Upload} />
            <CompactStatCard label="Reading" value={dashboard?.reading_in_progress} icon={BookOpen} />
            <CompactStatCard label="Completed" value={dashboard?.reading_completed} icon={CheckCircle2} />
          </>
        )}
      </div>

      <div className="grid gap-4 xl:grid-cols-12">
        <Card variant="default" padding="sm" className="xl:col-span-4">
          <div className="mb-3 flex items-center gap-2.5">
            <CardIcon icon={Activity} className="h-8 w-8" />
            <h2 className="text-sm font-semibold text-foreground">Recent Activity</h2>
          </div>

          {activityQuery.isLoading && (
            <div className="space-y-2">
              {Array.from({ length: 4 }).map((_, index) => (
                <Skeleton key={index} className="h-10 w-full" />
              ))}
            </div>
          )}

          {activityQuery.error && (
            <p className="text-sm text-destructive">{getErrorMessage(activityQuery.error)}</p>
          )}

          {!activityQuery.isLoading && !activityQuery.data?.length && (
            <p className="py-4 text-center text-sm text-muted-foreground">No activity yet.</p>
          )}

          <ol className="space-y-0">
            {activityQuery.data?.slice(0, 6).map((item, index, items) => (
              <li key={item.id} className="relative flex gap-3 pb-4 last:pb-0">
                {index < items.length - 1 && (
                  <span
                    aria-hidden
                    className="absolute left-[5px] top-3.5 h-[calc(100%-0.25rem)] w-px bg-border"
                  />
                )}
                <span className="relative z-10 mt-1 h-2.5 w-2.5 shrink-0 rounded-full border-2 border-accent bg-background" />
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium text-foreground">{item.title}</p>
                  <p className="mt-0.5 text-xs text-muted-foreground">
                    {formatShortDate(item.created_at)}
                  </p>
                </div>
              </li>
            ))}
          </ol>
        </Card>

        <Card variant="default" padding="sm" className="xl:col-span-5">
          <div className="mb-3 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2.5">
              <CardIcon icon={MessageSquare} className="h-8 w-8" />
              <h2 className="text-sm font-semibold text-foreground">Research Chat</h2>
            </div>
            <Link
              to={`/projects/${projectId}/chat`}
              className="text-xs font-medium text-secondary hover:text-foreground"
            >
              Open →
            </Link>
          </div>

          {sessionsQuery.isLoading || chatHistoryQuery.isLoading ? (
            <div className="space-y-2">
              <Skeleton className="h-12 w-full" />
              <Skeleton className="h-12 w-full" />
            </div>
          ) : !sessionsQuery.data?.length ? (
            <div className="flex flex-col items-center justify-center rounded-[var(--radius-md)] border border-dashed border-border bg-muted/20 px-4 py-8 text-center">
              <MessageSquare className="mb-2 h-6 w-6 text-muted-foreground" />
              <p className="text-sm font-medium text-foreground">No conversations yet</p>
              <Link
                to={`/projects/${projectId}/chat`}
                className="mt-2 text-xs font-medium text-secondary hover:text-foreground"
              >
                Start researching →
              </Link>
            </div>
          ) : (
            <div className="space-y-2">
              <p className="text-xs font-medium text-muted-foreground">
                {sessionsQuery.data[0]?.title || "Latest session"}
              </p>
              {recentMessages.map((message) => (
                <div
                  key={message.id}
                  className={`rounded-[var(--radius-md)] px-3 py-2 text-sm leading-relaxed ${
                    message.role === "user"
                      ? "ml-4 bg-primary text-primary-foreground"
                      : "mr-4 bg-muted text-foreground"
                  }`}
                >
                  <p className="line-clamp-2">{message.content}</p>
                </div>
              ))}
            </div>
          )}
        </Card>

        <div className="space-y-3 xl:col-span-3">
          <Card variant="default" padding="sm">
            <div className="mb-3 flex items-center gap-2.5">
              <CardIcon icon={Tags} className="h-8 w-8" />
              <h2 className="text-sm font-semibold text-foreground">Top Tags</h2>
            </div>
            <div className="flex flex-wrap gap-1.5">
              {dashboardQuery.isLoading ? (
                <>
                  <Skeleton className="h-6 w-14 rounded-full" />
                  <Skeleton className="h-6 w-16 rounded-full" />
                </>
              ) : dashboard?.top_tags.length ? (
                dashboard.top_tags.map((tag) => (
                  <Tag key={tag} variant="accent" size="sm">
                    {tag}
                  </Tag>
                ))
              ) : (
                <p className="text-sm text-muted-foreground">No tags yet.</p>
              )}
            </div>
          </Card>

          <Card variant="default" padding="sm">
            <div className="mb-3 flex items-center justify-between gap-3">
              <div className="flex items-center gap-2.5">
                <CardIcon icon={TrendingUp} className="h-8 w-8" />
                <h2 className="text-sm font-semibold text-foreground">Progress</h2>
              </div>
              <MiniProgressRing value={readingDone} max={totalDocs || 1} />
            </div>
            <div className="space-y-2">
              <div className="flex items-end justify-between">
                <span className="text-2xl font-semibold tracking-tight text-foreground">
                  {progressPercent}%
                </span>
                <span className="text-xs text-muted-foreground">
                  {readingDone}/{totalDocs}
                </span>
              </div>
              <div className="h-1.5 overflow-hidden rounded-full bg-muted">
                <div
                  className="h-full rounded-full bg-accent transition-all duration-500"
                  style={{ width: `${progressPercent}%` }}
                />
              </div>
              <MiniBarChart value={progressPercent} bars={10} className="h-5" />
            </div>
          </Card>

          <Card variant="default" padding="sm">
            <div className="mb-3 flex items-center gap-2.5">
              <CardIcon icon={BookOpen} className="h-8 w-8" />
              <h2 className="text-sm font-semibold text-foreground">Reading Status</h2>
            </div>
            <div className="space-y-2">
              <ReadingRow label="In progress" value={readingActive} tone="accent" />
              <ReadingRow label="Completed" value={readingDone} tone="success" />
              <ReadingRow label="Not started" value={notStarted} tone="muted" />
            </div>
          </Card>
        </div>
      </div>
    </section>
  );
}

function ReadingRow({
  label,
  value,
  tone,
}: {
  label: string;
  value: number;
  tone: "accent" | "success" | "muted";
}) {
  const dotClass =
    tone === "accent" ? "bg-accent" : tone === "success" ? "bg-success" : "bg-muted-foreground/40";

  return (
    <div className="flex items-center justify-between gap-3">
      <div className="flex items-center gap-2">
        <span className={`h-1.5 w-1.5 rounded-full ${dotClass}`} />
        <span className="text-xs text-muted-foreground">{label}</span>
      </div>
      <span className="text-sm font-semibold text-foreground">{value}</span>
    </div>
  );
}
