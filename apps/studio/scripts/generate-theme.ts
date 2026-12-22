import { writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { generateMonochromeThemeCss } from "../lib/theme-mono";
import { generateRenderThemeCss } from "../lib/theme-render";

const themeArg = process.argv.find((arg) => arg.startsWith("--theme="));
const requestedTheme = (
  themeArg?.split("=")[1] ??
  process.env.PORTFOLIO_THEME ??
  "render"
).toLowerCase();

const isMono = requestedTheme === "mono";
const css = isMono ? generateMonochromeThemeCss() : generateRenderThemeCss();
const label = isMono ? "Mono Contrast (preserved)" : "Render.com";

const outPath = path.join(
  path.dirname(fileURLToPath(import.meta.url)),
  "..",
  "app",
  "theme.generated.css"
);
writeFileSync(outPath, css);
console.log(`Wrote ${label} theme CSS to ${outPath}`);
