import { Bell, Brain, Bug, Languages, Moon, Search, Settings2, Sun } from "lucide-react";
import { useEffect, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardIcon, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { MiniBarChart } from "@/design-system";
import { useDeveloperMode } from "@/features/settings/DeveloperModeProvider";
import { useTheme } from "@/features/settings/ThemeProvider";

type LocalPreferences = {
  language: string;
  notifications: boolean;
  llmProvider: string;
  defaultModel: string;
  chunkSize: string;
  embeddingModel: string;
};

const STORAGE_KEY = "insightforge-local-preferences";

export function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const { settings, updateSetting, resetSettings } = useDeveloperMode();
  const [prefs, setPrefs] = useState<LocalPreferences>({
    language: "English",
    notifications: true,
    llmProvider: "gemini",
    defaultModel: "gemini-2.0-flash",
    chunkSize: "800",
    embeddingModel: "sentence-transformers/all-MiniLM-L6-v2",
  });

  useEffect(() => {
    const saved = window.localStorage.getItem(STORAGE_KEY);
    if (saved) {
      try {
        setPrefs((current) => ({ ...current, ...(JSON.parse(saved) as Partial<LocalPreferences>) }));
      } catch {
        // ignore malformed local storage
      }
    }
  }, []);

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(prefs));
  }, [prefs]);

  function updatePref<K extends keyof LocalPreferences>(key: K, value: LocalPreferences[K]) {
    setPrefs((current) => ({ ...current, [key]: value }));
  }

  return (
    <div className="space-y-8">
      <Card hoverable>
        <CardContent className="grid gap-6 p-5 xl:grid-cols-[1.2fr_0.8fr]">
          <div>
            <Badge variant="secondary" className="mb-4 w-fit">
              <Settings2 className="mr-1 h-3.5 w-3.5" />
              Workspace
            </Badge>
            <h1 className="text-4xl font-semibold tracking-tight">Settings</h1>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <Metric label="Theme" value={theme} />
            <Metric label="Provider" value={prefs.llmProvider} />
            <Metric label="Alerts" value={prefs.notifications ? "On" : "Off"} />
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={Sun} />
              <CardTitle>Appearance</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="flex gap-3">
              <button
                type="button"
                onClick={() => setTheme("light")}
                className={`flex flex-1 items-center justify-center gap-2 rounded-[var(--radius-md)] px-4 py-3 transition-all duration-200 ${
                  theme === "light"
                    ? "bg-white shadow-[var(--shadow-md)] ring-1 ring-accent/40"
                    : "bg-white/55 hover:-translate-y-0.5"
                }`}
              >
                <Sun className="h-4 w-4" />
                Light
              </button>
              <button
                type="button"
                onClick={() => setTheme("dark")}
                className={`flex flex-1 items-center justify-center gap-2 rounded-[var(--radius-md)] px-4 py-3 transition-all duration-200 ${
                  theme === "dark"
                    ? "bg-white shadow-[var(--shadow-md)] ring-1 ring-accent/40"
                    : "bg-white/55 hover:-translate-y-0.5"
                }`}
              >
                <Moon className="h-4 w-4" />
                Dark
              </button>
            </div>
          </CardContent>
        </Card>

        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={Bell} />
              <CardTitle>Language & Notifications</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <label className="block space-y-2">
              <span className="text-sm font-medium">
                <Languages className="mr-2 inline h-4 w-4" />
                Language
              </span>
              <Input value={prefs.language} onChange={(event) => updatePref("language", event.target.value)} />
            </label>
            <label className="flex items-center justify-between rounded-[var(--radius-md)] bg-white/55 px-4 py-3">
              <span className="text-sm font-medium">Notifications</span>
              <input
                type="checkbox"
                checked={prefs.notifications}
                onChange={(event) => updatePref("notifications", event.target.checked)}
              />
            </label>
          </CardContent>
        </Card>

        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={Brain} />
              <CardTitle>LLM Defaults</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <Field label="LLM Provider" value={prefs.llmProvider} onChange={(value) => updatePref("llmProvider", value)} />
            <Field label="Default Model" value={prefs.defaultModel} onChange={(value) => updatePref("defaultModel", value)} />
          </CardContent>
        </Card>

        <Card hoverable>
          <CardHeader>
            <div className="flex items-center gap-3">
              <CardIcon icon={Search} />
              <CardTitle>Retrieval Defaults</CardTitle>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <Field label="Chunk Size" value={prefs.chunkSize} onChange={(value) => updatePref("chunkSize", value)} />
            <Field label="Embedding Model" value={prefs.embeddingModel} onChange={(value) => updatePref("embeddingModel", value)} />
          </CardContent>
        </Card>

        <Card hoverable className="xl:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                <CardIcon icon={Bug} />
                <CardTitle>Developer Mode</CardTitle>
              </div>
              <Button variant="outline" size="sm" onClick={resetSettings}>
                Reset Debug Settings
              </Button>
            </div>
          </CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-2">
            <ToggleRow
              label="Enable Debug Mode"
              description="Unlock the AI Debug Console and developer observability tools."
              checked={settings.enabled}
              onChange={(checked) => updateSetting("enabled", checked)}
            />
            <ToggleRow
              label="Show Retrieval Details"
              checked={settings.showRetrievalDetails}
              onChange={(checked) => updateSetting("showRetrievalDetails", checked)}
            />
            <ToggleRow
              label="Show Tool Calls"
              checked={settings.showToolCalls}
              onChange={(checked) => updateSetting("showToolCalls", checked)}
            />
            <ToggleRow
              label="Show API Timings"
              checked={settings.showApiTimings}
              onChange={(checked) => updateSetting("showApiTimings", checked)}
            />
            <ToggleRow
              label="Show Token Usage"
              checked={settings.showTokenUsage}
              onChange={(checked) => updateSetting("showTokenUsage", checked)}
            />
            <ToggleRow
              label="Show Cost Estimates"
              checked={settings.showCostEstimates}
              onChange={(checked) => updateSetting("showCostEstimates", checked)}
            />
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

function Field({ label, value, onChange }: { label: string; value: string; onChange: (value: string) => void }) {
  return (
    <label className="block space-y-2">
      <span className="text-sm font-medium">{label}</span>
      <Input value={value} onChange={(event) => onChange(event.target.value)} />
    </label>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="ds-card ds-card-surface rounded-[var(--radius-xl)] p-4 transition-all duration-300 hover:-translate-y-0.5">
      <p className="text-xs font-medium text-muted-foreground">{label}</p>
      <p className="mt-2 text-lg font-semibold capitalize">{value}</p>
      <MiniBarChart value={value.length * 3} className="mt-3 h-5" tone="muted" />
    </div>
  );
}

function ToggleRow({
  label,
  description,
  checked,
  onChange,
}: {
  label: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}) {
  return (
    <label className="flex items-start justify-between gap-3 rounded-[var(--radius-md)] bg-white/55 px-4 py-3">
      <span>
        <span className="block text-sm font-medium">{label}</span>
        {description && <span className="mt-1 block text-xs text-muted-foreground">{description}</span>}
      </span>
      <input type="checkbox" checked={checked} onChange={(event) => onChange(event.target.checked)} />
    </label>
  );
}
