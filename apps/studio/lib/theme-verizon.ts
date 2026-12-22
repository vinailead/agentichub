// Verizon-inspired direction: red/black/white, matching Vinoth's employer
// branding. Base red (#E00000), near-black (#161823), and grays (#F5F5F7,
// #D8DADA) verified against the real hex values Verizon's own site ships
// in its CSS (scraped from verizon.com, not guessed). Hand-authored rather
// than M3-generated for the same reason as Mono Contrast: M3's algorithmic
// chroma would drift away from the real brand red. All text/background
// pairs checked >= 4.5:1 (WCAG AA) in both light and dark.
const LIGHT: Record<string, string> = {
  primary: "#E00000",
  "on-primary": "#FFFFFF",
  "primary-container": "#FFDBDB",
  "on-primary-container": "#4A0000",
  secondary: "#4A4A4A",
  "on-secondary": "#FFFFFF",
  "secondary-container": "#ECECEC",
  "on-secondary-container": "#232323",
  tertiary: "#161823",
  "on-tertiary": "#FFFFFF",
  "tertiary-container": "#E5E5E5",
  "on-tertiary-container": "#161823",
  error: "#BA1A1A",
  "on-error": "#FFFFFF",
  "error-container": "#FFDAD6",
  "on-error-container": "#410002",
  background: "#FFFFFF",
  "on-background": "#161823",
  surface: "#FFFFFF",
  "on-surface": "#161823",
  "surface-variant": "#F5F5F7",
  "on-surface-variant": "#3A3A3E",
  outline: "#8A8A8E",
  "outline-variant": "#D8DADA",
};

const DARK: Record<string, string> = {
  primary: "#FF6B6B",
  "on-primary": "#161823",
  "primary-container": "#4A0000",
  "on-primary-container": "#FFDBDB",
  secondary: "#C7C7C7",
  "on-secondary": "#232323",
  "secondary-container": "#3A3A3E",
  "on-secondary-container": "#ECECEC",
  tertiary: "#E8E8E8",
  "on-tertiary": "#161823",
  "tertiary-container": "#3A3A3E",
  "on-tertiary-container": "#E5E5E5",
  error: "#FFB4AB",
  "on-error": "#690005",
  "error-container": "#93000A",
  "on-error-container": "#FFDAD6",
  background: "#161823",
  "on-background": "#F5F5F7",
  surface: "#161823",
  "on-surface": "#F5F5F7",
  "surface-variant": "#2A2C33",
  "on-surface-variant": "#D8DADA",
  outline: "#8A8A8E",
  "outline-variant": "#3A3A3E",
};

function declarations(roles: Record<string, string>): string {
  return Object.entries(roles)
    .map(([name, hex]) => `  --md-sys-color-${name}: ${hex};`)
    .join("\n");
}

export function generateVerizonThemeCss(): string {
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
