/**
 * InsightForge AI — Design System Tokens
 * Canonical palette and spacing values for the green research workspace theme.
 */

export const palette = {
  primary: "#051F20",
  secondary: "#0B2B26",
  surface: "#163832",
  card: "#235347",
  accent: "#8EB69B",
  background: "#DAF1DE",
} as const;

export const semantic = {
  foreground: palette.primary,
  foregroundMuted: "rgba(5, 31, 32, 0.72)",
  foregroundOnDark: palette.background,
  destructive: "#9D3C35",
  success: "#3E7A60",
  warning: "#B58A3C",
  border: "rgba(11, 43, 38, 0.12)",
  borderStrong: "rgba(11, 43, 38, 0.2)",
  ring: "rgba(35, 83, 71, 0.35)",
} as const;

export const radius = {
  sm: "0.5rem",
  md: "0.75rem",
  lg: "1rem",
  xl: "1.25rem",
  full: "9999px",
} as const;

export const shadow = {
  xs: "0 1px 2px rgba(5, 31, 32, 0.05)",
  sm: "0 4px 12px rgba(5, 31, 32, 0.06)",
  md: "0 10px 30px rgba(5, 31, 32, 0.08)",
  lg: "0 18px 45px rgba(5, 31, 32, 0.12)",
  focus: "0 0 0 3px rgba(142, 182, 155, 0.35)",
} as const;

export const spacing = {
  cardPadding: "1.5rem",
  cardGap: "1rem",
  sectionGap: "2rem",
  pageGap: "2rem",
  inputHeight: "2.75rem",
  buttonHeight: "2.5rem",
  buttonHeightSm: "2.25rem",
  buttonHeightLg: "2.75rem",
} as const;

export const typography = {
  fontFamily: '"Inter", system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif',
  fontSize: {
    xs: "0.75rem",
    sm: "0.875rem",
    base: "1rem",
    lg: "1.125rem",
    xl: "1.25rem",
    "2xl": "1.5rem",
    "3xl": "1.875rem",
    "4xl": "2.25rem",
  },
  fontWeight: {
    normal: "400",
    medium: "500",
    semibold: "600",
    bold: "700",
  },
  lineHeight: {
    tight: "1.25",
    normal: "1.5",
    relaxed: "1.625",
  },
} as const;

export const motion = {
  durationFast: "150ms",
  durationNormal: "200ms",
  durationSlow: "300ms",
  easing: "cubic-bezier(0.4, 0, 0.2, 1)",
} as const;

export const iconSize = {
  xs: 14,
  sm: 16,
  md: 20,
  lg: 24,
  xl: 32,
} as const;

/** Tailwind size classes for the Icon component */
export const iconSizes = {
  xs: "h-3.5 w-3.5",
  sm: "h-4 w-4",
  md: "h-5 w-5",
  lg: "h-6 w-6",
  xl: "h-8 w-8",
} as const;
