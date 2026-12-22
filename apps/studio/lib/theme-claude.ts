// Claude/Anthropic brand-inspired direction. Colors are Anthropic's actual
// published brand values (dark #141413, light #faf9f5, orange accent
// #d97757, blue #6a9bcc, green #788c5d — from the brand-guidelines skill,
// not guessed). Anthropic's own brand pairs these accents with dark text,
// not white — checked white-on-accent fails WCAG AA (~3:1) at these exact
// brand hex values, so on-primary/secondary/tertiary use the dark brand
// color instead, matching how the brand actually uses them. Typography
// stays DM Sans per instruction, not the brand's Poppins/Lora.
const LIGHT: Record<string, string> = {
  primary: "#D97757",
  "on-primary": "#141413",
  "primary-container": "#F3DBD1",
  "on-primary-container": "#5C2C15",
  secondary: "#6A9BCC",
  "on-secondary": "#141413",
  "secondary-container": "#DCE8F3",
  "on-secondary-container": "#1A3A54",
  tertiary: "#788C5D",
  "on-tertiary": "#141413",
  "tertiary-container": "#E1E8D7",
  "on-tertiary-container": "#2E3A20",
  error: "#BA1A1A",
  "on-error": "#FFFFFF",
  "error-container": "#FFDAD6",
  "on-error-container": "#410002",
  background: "#FAF9F5",
  "on-background": "#141413",
  // Card/surface fill: a warm, low-intensity tan a step above the page
  // cream — softer than a literal read of Anthropic's documented "Light
  // Gray — subtle backgrounds" swatch, which felt too cool/gray-leaning
  // as a card fill next to the warm accent palette.
  surface: "#F2ECDD",
  "on-surface": "#141413",
  "surface-variant": "#E9E1CC",
  "on-surface-variant": "#43423C",
  outline: "#B0AEA5",
  "outline-variant": "#DCD3BC",
};

const DARK: Record<string, string> = {
  primary: "#E8916A",
  "on-primary": "#141413",
  "primary-container": "#5C2C15",
  "on-primary-container": "#F3DBD1",
  secondary: "#8FB6DE",
  "on-secondary": "#141413",
  "secondary-container": "#1A3A54",
  "on-secondary-container": "#DCE8F3",
  tertiary: "#9AAD82",
  "on-tertiary": "#141413",
  "tertiary-container": "#2E3A20",
  "on-tertiary-container": "#E1E8D7",
  error: "#FFB4AB",
  "on-error": "#690005",
  "error-container": "#93000A",
  "on-error-container": "#FFDAD6",
  background: "#141413",
  "on-background": "#FAF9F5",
  // Same principle as light mode: warm, low-intensity, a step above the
  // page background rather than matching it.
  surface: "#1D1A15",
  "on-surface": "#FAF9F5",
  "surface-variant": "#26221A",
  "on-surface-variant": "#CFCDC3",
  outline: "#8A897F",
  "outline-variant": "#322C21",
};

function declarations(roles: Record<string, string>): string {
  return Object.entries(roles)
    .map(([name, hex]) => `  --md-sys-color-${name}: ${hex};`)
    .join("\n");
}

export function generateClaudeThemeCss(): string {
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
