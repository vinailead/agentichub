import { describe, it, expect } from "vitest";
import { generateMonochromeThemeCss } from "./theme-mono";

describe("generateMonochromeThemeCss", () => {
  const css = generateMonochromeThemeCss();

  it("defines a different primary color for light vs dark", () => {
    const rootBlock = css.split("@media")[0];
    const lightPrimary = rootBlock.match(/--md-sys-color-primary: (#[0-9A-Fa-f]+);/)?.[1];
    expect(lightPrimary).toBeDefined();
    expect(css).not.toContain(`--md-sys-color-primary: ${lightPrimary};\n}\n\n:root[data-theme="dark"]`);
  });

  it("defines both a system-preference dark block and an explicit [data-theme] override", () => {
    expect(css).toContain("@media (prefers-color-scheme: dark)");
    expect(css).toContain(':root[data-theme="dark"]');
    expect(css).toContain(':root[data-theme="light"]');
  });

  it("defines the full set of M3 color roles used by the site", () => {
    const requiredRoles = [
      "primary", "on-primary", "primary-container", "on-primary-container",
      "secondary", "on-secondary", "secondary-container", "on-secondary-container",
      "surface", "on-surface", "surface-variant", "on-surface-variant",
      "outline", "background", "on-background", "error", "on-error",
    ];
    for (const role of requiredRoles) {
      expect(css).toContain(`--md-sys-color-${role}:`);
    }
  });
});
