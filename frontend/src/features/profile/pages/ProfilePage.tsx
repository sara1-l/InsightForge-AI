import { Activity, Mail, UserCircle2 } from "lucide-react";
import { Card, CardContent, CardHeader, CardIcon, CardTitle } from "@/components/ui/card";
import { MiniBarChart } from "@/design-system";
import { useAuth } from "@/features/auth/AuthProvider";

export function ProfilePage() {
  const { user } = useAuth();

  return (
    <div className="space-y-8">
      <Card hoverable>
        <CardContent className="grid gap-6 p-5 xl:grid-cols-[1.2fr_0.8fr]">
          <div className="flex items-start gap-4">
            <CardIcon icon={UserCircle2} className="h-12 w-12" />
            <div>
              <h1 className="text-4xl font-semibold tracking-tight">{user?.full_name || "Research User"}</h1>
              <p className="mt-2 text-sm text-muted-foreground">{user?.email}</p>
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Stat label="Account" value={user?.is_active ? "Active" : "Inactive"} />
            <Stat label="Created" value={user?.created_at?.slice(0, 10) ?? "—"} />
            <Stat label="Updated" value={user?.updated_at?.slice(0, 10) ?? "—"} />
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={UserCircle2} />
              <CardTitle>Identity</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-3">
            <InfoRow icon={UserCircle2} label="Full name" value={user?.full_name || "Not set"} />
            <InfoRow icon={Mail} label="Email" value={user?.email || "—"} />
            <InfoRow icon={Activity} label="Status" value={user?.is_active ? "Active" : "Inactive"} />
          </CardContent>
        </Card>

        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={Activity} />
              <CardTitle>Account Activity</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-2">
            <TimelineItem title="Session authenticated" />
            <TimelineItem title="Workspace available" />
            <TimelineItem title="Theme preferences supported" />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function InfoRow({
  icon: Icon,
  label,
  value,
}: {
  icon: typeof UserCircle2;
  label: string;
  value: string;
}) {
  return (
    <div className="flex items-center gap-3 rounded-[var(--radius-md)] bg-white/55 p-4 transition-all duration-200 hover:-translate-y-0.5 hover:shadow-[var(--shadow-xs)]">
      <div className="rounded-[var(--radius-md)] bg-muted/80 p-2.5 text-secondary">
        <Icon className="h-4 w-4" />
      </div>
      <div>
        <p className="text-xs font-medium text-muted-foreground">{label}</p>
        <p className="mt-0.5 text-sm font-semibold">{value}</p>
      </div>
    </div>
  );
}

function TimelineItem({ title }: { title: string }) {
  return (
    <div className="rounded-[var(--radius-md)] bg-white/55 px-4 py-3 transition-all duration-200 hover:-translate-y-0.5">
      <p className="text-sm font-medium">{title}</p>
    </div>
  );
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="ds-card ds-card-surface rounded-[var(--radius-xl)] p-4 transition-all duration-300 hover:-translate-y-0.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="mt-2 text-lg font-semibold">{value}</p>
      <MiniBarChart value={value.length * 4} className="mt-3 h-5" />
    </div>
  );
}
