import {
  createContext,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from "react";

export interface DeveloperModeSettings {
  enabled: boolean;
  showRetrievalDetails: boolean;
  showToolCalls: boolean;
  showApiTimings: boolean;
  showTokenUsage: boolean;
  showCostEstimates: boolean;
}

const STORAGE_KEY = "insightforge-developer-mode";

const DEFAULT_SETTINGS: DeveloperModeSettings = {
  enabled: false,
  showRetrievalDetails: true,
  showToolCalls: true,
  showApiTimings: true,
  showTokenUsage: true,
  showCostEstimates: true,
};

interface DeveloperModeContextValue {
  settings: DeveloperModeSettings;
  updateSetting: <K extends keyof DeveloperModeSettings>(
    key: K,
    value: DeveloperModeSettings[K]
  ) => void;
  resetSettings: () => void;
}

const DeveloperModeContext = createContext<DeveloperModeContextValue | null>(null);

export function DeveloperModeProvider({ children }: { children: ReactNode }) {
  const [settings, setSettings] = useState<DeveloperModeSettings>(() => {
    if (typeof window === "undefined") return DEFAULT_SETTINGS;
    const stored = window.localStorage.getItem(STORAGE_KEY);
    if (!stored) return DEFAULT_SETTINGS;
    try {
      return { ...DEFAULT_SETTINGS, ...(JSON.parse(stored) as Partial<DeveloperModeSettings>) };
    } catch {
      return DEFAULT_SETTINGS;
    }
  });

  useEffect(() => {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  }, [settings]);

  const value = useMemo<DeveloperModeContextValue>(
    () => ({
      settings,
      updateSetting: (key, value) => {
        setSettings((current) => ({ ...current, [key]: value }));
      },
      resetSettings: () => setSettings(DEFAULT_SETTINGS),
    }),
    [settings]
  );

  return (
    <DeveloperModeContext.Provider value={value}>{children}</DeveloperModeContext.Provider>
  );
}

export function useDeveloperMode() {
  const context = useContext(DeveloperModeContext);
  if (!context) {
    throw new Error("useDeveloperMode must be used within DeveloperModeProvider");
  }
  return context;
}
