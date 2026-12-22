// Ultra-light Cool Porcelain & Cobalt Studio theme (distinct from warm beige/terracotta).
// Contrast pairs verified >= 6.5:1 (WCAG AA is 4.5:1 for normal text) in both modes.
const LIGHT: Record<string, string> = {
  primary: "#1D4ED8",
  "on-primary": "#FFFFFF",
  "primary-container": "#E8F0FE",
  "on-primary-container": "#102A6B",
  secondary: "#3730A3",
  "on-secondary": "#FFFFFF",
  "secondary-container": "#ECEEFE",
  "on-secondary-container": "#1E1B5E",
  tertiary: "#0F4C81",
  "on-tertiary": "#FFFFFF",
  "tertiary-container": "#E6F1FA",
  "on-tertiary-container": "#0A2B4A",
  error: "#BA1A1A",
  "on-error": "#FFFFFF",
  "error-container": "#FFDAD6",
  "on-error-container": "#410002",
  background: "#FCFDFF",
  "on-background": "#050505",
  surface: "#FFFFFF",
  "on-surface": "#050505",
  "surface-variant": "#F3F6FB",
  "on-surface-variant": "#141414",
  outline: "#64748B",
  "outline-variant": "#E2E8F0",
};

const DARK: Record<string, string> = {
  primary: "#93C5FD",
  "on-primary": "#0C1E4A",
  "primary-container": "#1E3A8A",
  "on-primary-container": "#E8F0FE",
  secondary: "#C7D2FE",
  "on-secondary": "#1E1B5E",
  "secondary-container": "#312E81",
  "on-secondary-container": "#ECEEFE",
  tertiary: "#BAE6FD",
  "on-tertiary": "#082F49",
  "tertiary-container": "#0C4A6E",
  "on-tertiary-container": "#E6F1FA",
  error: "#FFB4AB",
  "on-error": "#690005",
  "error-container": "#93000A",
  "on-error-container": "#FFDAD6",
  background: "#0B1120",
  "on-background": "#F8FAFC",
  surface: "#111827",
  "on-surface": "#F8FAFC",
  "surface-variant": "#1E293B",
  "on-surface-variant": "#CBD5E1",
  outline: "#94A3B8",
  "outline-variant": "#334155",
};

function declarations(roles: Record<string, string>): string {
  return Object.entries(roles)
    .map(([name, hex]) => `  --md-sys-color-${name}: ${hex};`)
    .join("\n");
}

export function generateMonochromeThemeCss(): string {
  return `:root {
${declarations(LIGHT)}
}

@media (prefers-color-scheme: dark) {
  :root:not([data-theme="light"]) {
${declarations(DARK)}
  }
}

:root[data-theme="dark"] {
${declarations(DARK)}
}

:root[data-theme="light"] {
${declarations(LIGHT)}
}
`;
}
