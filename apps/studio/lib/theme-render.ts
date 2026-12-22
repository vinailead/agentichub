// Render.com brand-inspired theme generator.
// High-contrast obsidian & crisp white architectural foundation paired with
// Render's signature Electric Violet (#8A05FF), Soft Lavender (#E7DBFF), and
// Ice Blue (#E0F4FF) accents. Not active by default — swap the import in
// scripts/generate-theme.ts when you want to activate it.
const LIGHT: Record<string, string> = {
  primary: "#8A05FF",
  "on-primary": "#FFFFFF",
  "primary-container": "#F4F4F5",
  "on-primary-container": "#18181B",
  secondary: "#0A0A0A",
  "on-secondary": "#FFFFFF",
  "secondary-container": "#F4F4F5",
  "on-secondary-container": "#18181B",
  tertiary: "#0369A1",
  "on-tertiary": "#FFFFFF",
  "tertiary-container": "#F4F4F5",
  "on-tertiary-container": "#18181B",
  error: "#DC2626",
  "on-error": "#FFFFFF",
  "error-container": "#FEE2E2",
  "on-error-container": "#7F1D1D",
  background: "#FFFFFF",
  "on-background": "#0D0D0D",
  surface: "#FAFAFA",
  "on-surface": "#0D0D0D",
  "surface-variant": "#F4F4F5",
  "on-surface-variant": "#3F3F46",
  outline: "#71717A",
  "outline-variant": "#E4E4E7",
};

const DARK: Record<string, string> = {
  primary: "#C084FC",
  "on-primary": "#1E003D",
  "primary-container": "#18181B",
  "on-primary-container": "#FAFAFA",
  secondary: "#E4E4E7",
  "on-secondary": "#09090B",
  "secondary-container": "#27272A",
  "on-secondary-container": "#FAFAFA",
  tertiary: "#7DD3FC",
  "on-tertiary": "#082F49",
  "tertiary-container": "#18181B",
  "on-tertiary-container": "#E4E4E7",
  error: "#FCA5A5",
  "on-error": "#450A0A",
  "error-container": "#7F1D1D",
  "on-error-container": "#FEE2E2",
  background: "#08080A",
  "on-background": "#FFFFFF",
  surface: "#111115",
  "on-surface": "#FFFFFF",
  "surface-variant": "#18181E",
  "on-surface-variant": "#A1A1AA",
  outline: "#52525B",
  "outline-variant": "#26262E",
};

function declarations(roles: Record<string, string>): string {
  return Object.entries(roles)
    .map(([name, hex]) => `  --md-sys-color-${name}: ${hex};`)
    .join("\n");
}

export function generateRenderThemeCss(): string {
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
