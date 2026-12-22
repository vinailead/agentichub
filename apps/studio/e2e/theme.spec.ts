import { test, expect, type Page } from "@playwright/test";

/**
 * Regression guard for the "two competing token systems silently diverge"
 * bug class.
 *
 * This codebase layers shadcn's generated color tokens (--background,
 * --primary, --primary-foreground, ...) on top of Material 3 seed-derived
 * tokens (--md-sys-color-*). Two real bugs have come from these systems
 * disagreeing:
 *
 *   1. A name COLLISION bug: shadcn's own :root/.dark blocks silently won
 *      the cascade for --color-primary/--color-secondary/--color-background
 *      /--font-sans, overriding the seed-derived M3 values with shadcn's
 *      generic neutral-gray defaults.
 *   2. A PARTIAL-FIX bug: fixing (1) only for the 4 colliding names left
 *      ~20 non-colliding shadcn token names (--foreground,
 *      --primary-foreground, --border, etc.) permanently frozen at their
 *      light-mode values, because they were never re-pointed at M3 and the
 *      shadcn ".dark" class that would have toggled them is never applied
 *      by anything in this app. This broke shadcn's X/X-foreground pairing
 *      in dark mode (e.g. a light-ish --primary paired with a light-locked
 *      --primary-foreground), producing near-invisible button text.
 *
 * These tests assert, against the real rendered page, that every
 * shadcn-namespaced color token still tracks its M3 source in both color
 * schemes, and that dark-mode text-on-background pairs are actually
 * readable (WCAG contrast), so both bugs above would fail CI if
 * reintroduced.
 */

function relativeLuminance(hex: string): number {
  const c = hex.replace("#", "");
  const r = parseInt(c.slice(0, 2), 16) / 255;
  const g = parseInt(c.slice(2, 4), 16) / 255;
  const b = parseInt(c.slice(4, 6), 16) / 255;
  const linearize = (channel: number) =>
    channel <= 0.03928 ? channel / 12.92 : Math.pow((channel + 0.055) / 1.055, 2.4);
  const [R, G, B] = [linearize(r), linearize(g), linearize(b)];
  return 0.2126 * R + 0.7152 * G + 0.0722 * B;
}

/** WCAG 2.x contrast ratio between two colors, order-independent. */
function contrastRatio(hexA: string, hexB: string): number {
  const lA = relativeLuminance(hexA);
  const lB = relativeLuminance(hexB);
  const lighter = Math.max(lA, lB);
  const darker = Math.min(lA, lB);
  return (lighter + 0.05) / (darker + 0.05);
}

/** rgb(r, g, b) / rgba(r, g, b, a) computed-style string -> "#rrggbb" */
function rgbStringToHex(rgb: string): string {
  const match = rgb.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)/);
  if (!match) {
    throw new Error(`Unrecognized computed color format: ${rgb}`);
  }
  const [, r, g, b] = match;
  const toHex = (n: string) => Number(n).toString(16).padStart(2, "0");
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}

/**
 * Parses any computed-style color string Chromium may return — rgb()/rgba()
 * for opaque sRGB-sourced colors, or oklab(L a b / alpha) for colors sourced
 * from oklch()/color-mix() with a fractional alpha (Chromium's serialization
 * differs by source color space and opacity) — into {hex, alpha}. Needed
 * because this codebase's dark: utilities (e.g. bg-input/30) legitimately
 * resolve to translucent oklab colors once the dark variant is active.
 */
function parseComputedColor(value: string): { hex: string; alpha: number } {
  const rgbMatch = value.match(/rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)(?:\s*,\s*([\d.]+))?\s*\)/);
  if (rgbMatch) {
    const [, r, g, b, a] = rgbMatch;
    const toHex = (n: string) => Number(n).toString(16).padStart(2, "0");
    return { hex: `#${toHex(r)}${toHex(g)}${toHex(b)}`, alpha: a !== undefined ? Number(a) : 1 };
  }

  const oklabMatch = value.match(
    /oklab\(\s*([\d.]+)\s+(-?[\d.]+)\s+(-?[\d.]+)(?:\s*\/\s*([\d.]+))?\s*\)/
  );
  if (oklabMatch) {
    const [, lStr, aStr, bStr, alphaStr] = oklabMatch;
    const L = Number(lStr);
    const a = Number(aStr);
    const b = Number(bStr);
    // Björn Ottosson's OKLab -> linear sRGB matrices.
    const l_ = L + 0.3963377774 * a + 0.2158037573 * b;
    const m_ = L - 0.1055613458 * a - 0.0638541728 * b;
    const s_ = L - 0.0894841775 * a - 1.291485548 * b;
    const l = l_ ** 3;
    const m = m_ ** 3;
    const s = s_ ** 3;
    const linear = [
      +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
      -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
      -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
    ];
    const gammaEncode = (c: number) => {
      const clamped = Math.min(Math.max(c, 0), 1);
      return clamped <= 0.0031308
        ? 12.92 * clamped
        : 1.055 * Math.pow(clamped, 1 / 2.4) - 0.055;
    };
    const [r255, g255, b255] = linear.map((c) => Math.round(gammaEncode(c) * 255));
    const toHex = (n: number) => Math.min(Math.max(n, 0), 255).toString(16).padStart(2, "0");
    return {
      hex: `#${toHex(r255)}${toHex(g255)}${toHex(b255)}`,
      alpha: alphaStr !== undefined ? Number(alphaStr) : 1,
    };
  }

  throw new Error(`Unrecognized computed color format: ${value}`);
}

function hexToRgb(hex: string): [number, number, number] {
  const c = hex.replace("#", "");
  return [parseInt(c.slice(0, 2), 16), parseInt(c.slice(2, 4), 16), parseInt(c.slice(4, 6), 16)];
}

function rgbToHex(r: number, g: number, b: number): string {
  const toHex = (n: number) => Math.round(Math.min(Math.max(n, 0), 255)).toString(16).padStart(2, "0");
  return `#${toHex(r)}${toHex(g)}${toHex(b)}`;
}

/**
 * Standard "over" alpha compositing: blends a foreground color (with alpha)
 * onto an opaque backdrop, producing the color a viewer actually sees. Used
 * for translucent backgrounds (e.g. bg-input/30) where the raw
 * background-color alone isn't what's rendered on screen.
 */
function compositeOver(fgHex: string, fgAlpha: number, backdropHex: string): string {
  if (fgAlpha >= 1) return fgHex;
  const [fr, fg, fb] = hexToRgb(fgHex);
  const [br, bg, bb] = hexToRgb(backdropHex);
  return rgbToHex(
    fr * fgAlpha + br * (1 - fgAlpha),
    fg * fgAlpha + bg * (1 - fgAlpha),
    fb * fgAlpha + bb * (1 - fgAlpha)
  );
}

async function readRootVar(page: Page, name: string): Promise<string> {
  return page.evaluate(
    (cssVarName) => getComputedStyle(document.documentElement).getPropertyValue(cssVarName).trim(),
    name
  );
}

test.describe("Material 3 / shadcn token integration", () => {
  test("light mode: --color-primary tracks --md-sys-color-primary", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "light" });
    await page.goto("/");

    const colorPrimary = await readRootVar(page, "--color-primary");
    const mdPrimary = await readRootVar(page, "--md-sys-color-primary");

    expect(colorPrimary).not.toBe("");
    expect(colorPrimary).toBe(mdPrimary);
  });

  test("dark mode: --color-primary tracks --md-sys-color-primary AND differs from light mode", async ({
    page,
  }) => {
    await page.emulateMedia({ colorScheme: "light" });
    await page.goto("/");
    const lightPrimary = await readRootVar(page, "--color-primary");

    await page.emulateMedia({ colorScheme: "dark" });
    await page.reload();

    const darkColorPrimary = await readRootVar(page, "--color-primary");
    const darkMdPrimary = await readRootVar(page, "--md-sys-color-primary");

    // No collision: the shadcn-namespaced token still equals its M3 source.
    expect(darkColorPrimary).toBe(darkMdPrimary);
    // The mode actually switches: dark isn't silently reusing light's value.
    expect(darkColorPrimary).not.toBe(lightPrimary);
  });

  test("dark mode: every shadcn-namespaced color token tracks its M3 source", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/");

    // Raw shadcn variable -> its M3 source, mirroring app/globals.css's mapping.
    const pairs: Array<[shadcnVar: string, mdVar: string]> = [
      ["--background", "--md-sys-color-background"],
      ["--foreground", "--md-sys-color-on-background"],
      ["--card", "--md-sys-color-surface"],
      ["--card-foreground", "--md-sys-color-on-surface"],
      ["--popover", "--md-sys-color-surface"],
      ["--popover-foreground", "--md-sys-color-on-surface"],
      ["--primary", "--md-sys-color-primary"],
      ["--primary-foreground", "--md-sys-color-on-primary"],
      ["--secondary", "--md-sys-color-secondary-container"],
      ["--secondary-foreground", "--md-sys-color-on-secondary-container"],
      ["--muted", "--md-sys-color-surface-variant"],
      ["--muted-foreground", "--md-sys-color-on-surface-variant"],
      ["--accent", "--md-sys-color-tertiary-container"],
      ["--accent-foreground", "--md-sys-color-on-tertiary-container"],
      ["--destructive", "--md-sys-color-error"],
      ["--border", "--md-sys-color-outline-variant"],
      ["--input", "--md-sys-color-outline"],
      ["--ring", "--md-sys-color-primary"],
    ];

    for (const [shadcnVar, mdVar] of pairs) {
      const shadcnValue = await readRootVar(page, shadcnVar);
      const mdValue = await readRootVar(page, mdVar);
      // Guards against a vacuous pass: if the M3 layer failed to load,
      // both sides would be "" and toBe() below would still succeed.
      expect(mdValue, `${mdVar} should be a real, non-empty value`).not.toBe("");
      expect(shadcnValue, `${shadcnVar} should track ${mdVar}`).toBe(mdValue);
    }
  });

  test("dark mode: Hero 'View projects' button has readable contrast", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/");

    const button = page.getByRole("link", { name: /view projects/i });
    await expect(button).toBeVisible();

    const { bg, fg } = await button.evaluate((el) => {
      const style = getComputedStyle(el);
      return { bg: style.backgroundColor, fg: style.color };
    });

    const ratio = contrastRatio(rgbStringToHex(bg), rgbStringToHex(fg));

    // WCAG AA for normal-size text is 4.5:1; large/bold UI text is 3:1.
    // The pre-fix bug measured ~1.64:1 here (light-ish text on a light-ish
    // orange background) — well below either bar.
    expect(ratio).toBeGreaterThanOrEqual(4.5);
  });

  test("dark mode: active Projects filter tab has readable contrast", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await page.goto("/");

    const activeTab = page.getByRole("tab", { name: "All" });
    await expect(activeTab).toBeVisible();

    // The active tab's own background may be translucent in dark mode
    // (e.g. bg-input/30), so read its parent (TabsList)'s background too and
    // composite — the raw element background-color alone isn't what a
    // viewer actually sees.
    const { tabBg, tabFg, backdropBg } = await activeTab.evaluate((el) => {
      const style = getComputedStyle(el);
      const parentBg = el.parentElement
        ? getComputedStyle(el.parentElement).backgroundColor
        : "rgb(255, 255, 255)";
      return { tabBg: style.backgroundColor, tabFg: style.color, backdropBg: parentBg };
    });

    const { hex: tabBgHex, alpha: tabBgAlpha } = parseComputedColor(tabBg);
    const { hex: backdropHex } = parseComputedColor(backdropBg);
    const { hex: tabFgHex } = parseComputedColor(tabFg);
    const effectiveBg = compositeOver(tabBgHex, tabBgAlpha, backdropHex);

    const ratio = contrastRatio(effectiveBg, tabFgHex);

    // The pre-fix bug measured ~1.16:1 here (bg-background/text-foreground
    // both frozen near-identical dark values) — effectively invisible.
    expect(ratio).toBeGreaterThanOrEqual(4.5);
  });
});
