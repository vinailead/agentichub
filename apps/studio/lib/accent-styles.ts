// Cycles a theme's 3 accent roles across a set of cards for visual
// variety. Two representations of the same 3-way cycle:
// - border/chip: a colored top border + small icon chip (Skills section)
// - band/bandText: a solid colored banner block using the "container"
//   (light pastel) role + its readable "on-container" pair — same idea
//   as academy.claude.com's peach/cactus/heather swatch system, a full
//   colored block at the top of the card, not a border (Projects, Experience)
export const ACCENT_STYLES = [
  {
    border: "border-t-primary",
    chip: "bg-primary/18 text-primary",
    band: "bg-primary-container",
    bandText: "text-on-primary-container",
    tag: "border-primary/40 bg-primary/10 text-foreground",
  },
  {
    border: "border-t-secondary-raw",
    chip: "bg-secondary-raw/18 text-secondary-raw",
    band: "bg-secondary-container",
    bandText: "text-on-secondary-container",
    tag: "border-secondary-raw/40 bg-secondary-raw/10 text-foreground",
  },
  {
    border: "border-t-tertiary",
    chip: "bg-tertiary/18 text-tertiary",
    band: "bg-tertiary-container",
    bandText: "text-on-tertiary-container",
    tag: "border-tertiary/40 bg-tertiary/10 text-foreground",
  },
] as const;
