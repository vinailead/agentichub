// Clay.com brand-inspired theme generator.
// Anchored on Clay's signature warm cream canvas (#FFFAF0), tactile soft cream
// surfaces (#FAF5E8), deep teal (#1A3A3A), hot pink (#FF4D8B), soft lavender
// (#B8A4ED), mint (#A4D4C5), and warm ochre (#E8B94A) accents.
// Not active by default — swap the import in scripts/generate-theme.ts when
// you want to activate it.
const LIGHT: Record<string, string> = {
  primary: "#1A3A3A",
  "on-primary": "#FFFFFF",
  "primary-container": "#DFF2EC",
  "on-primary-container": "#0F2929",
  secondary: "#FF4D8B",
  "on-secondary": "#0A0A0A",
  "secondary-container": "#FFE4EE",
  "on-secondary-container": "#6B0F33",
  tertiary: "#6D4AFF",
  "on-tertiary": "#FFFFFF",
  "tertiary-container": "#EDE7FF",
  "on-tertiary-container": "#2B1870",
  error: "#C81E1E",
  "on-error": "#FFFFFF",
  "error-container": "#FDE8E8",
  "on-error-container": "#771D1D",
  background: "#FFFAF0",
  "on-background": "#0A0A0A",
  surface: "#FAF5E8",
  "on-surface": "#0A0A0A",
  "surface-variant": "#F2EBDA",
  "on-surface-variant": "#3A3A3A",
  outline: "#8C8577",
  "outline-variant": "#E4DAC6",
};

const DARK: Record<string, string> = {
  primary: "#A4D4C5",
  "on-primary": "#0B241E",
  "primary-container": "#1A3A3A",
  "on-primary-container": "#DFF2EC",
  secondary: "#FF7AA8",
  "on-secondary": "#2E0616",
  "secondary-container": "#6B0F33",
  "on-secondary-container": "#FFE4EE",
  tertiary: "#B8A4ED",
  "on-tertiary": "#1D1040",
  "tertiary-container": "#36236B",
  "on-tertiary-container": "#EDE7FF",
  error: "#F98080",
  "on-error": "#4A0A0A",
  "error-container": "#771D1D",
  "on-error-container": "#FDE8E8",
  background: "#141210",
  "on-background": "#FFFAF0",
  surface: "#1D1A17",
  "on-surface": "#FFFAF0",
  "surface-variant": "#27231E",
  "on-surface-variant": "#D6CFC0",
  outline: "#968E7E",
  "outline-variant": "#38322A",
};

function declarations(roles: Record<string, string>): string {
  return Object.entries(roles)
    .map(([name, hex]) => `  --md-sys-color-${name}: ${hex};`)
    .join("\n");
}

export function generateClayThemeCss(): string {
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
