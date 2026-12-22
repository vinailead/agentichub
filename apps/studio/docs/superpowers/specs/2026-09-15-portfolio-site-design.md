# vinothnataraj.com — Personal Portfolio Site

## Purpose

Replace pointing hiring managers (Senior Manager, Analytics / Senior Manager,
AI Strategy / CX Automation / Platform Strategy roles) at the Firstbloc
brand site with a personal portfolio under Vinoth's own name. Must read as both
a senior AI/analytics leader (quantified impact, e.g. $27M/Verizon-scale work,
13 yrs experience) and an active builder (7 shipped/in-flight AI projects during
the current 9-month period since last full-time role). The 9-month span must
never be presented as a gap — it is reframed as a continuous builder period via
a timeline of shipped work.

## Tech stack

- **Next.js** (React framework, 72% adoption per State of JS 2025 — the
  current default for interactive sites like this one), with **shadcn/ui**
  as the component approach: components are copied into the repo as owned
  source (not an opaque npm dependency), currently built on **Base UI**
  primitives (`@base-ui-components/react` — as of July 2026 shadcn/ui's
  default primitive layer, replacing Radix for new projects).
- Base UI verified directly against its release history, not a search
  summary: v1.8.0 shipped 2026-09-04 (11 days before this spec was written),
  on a steady monthly release cadence since v1.4.1 (Apr 2026); 10,903 GitHub
  stars; MIT license; built by the team behind Radix, Floating UI, and
  Material UI.
- This resolves the M3-component problem directly: no available React UI
  library actually implements Material Design 3 today (MUI is still
  Material Design 2 — its own M3 tracking issue, `mui/material-ui#29345`,
  has been open since 2021 and missed a 2024 target; `@material/web` is in
  maintenance mode with no active roadmap; `Actify`, a real React-native M3
  library, is solo-maintained and stale since Oct 2025). Since owning the
  component source is unavoidable either way, shadcn/ui + Base UI gives an
  actively-maintained, accessible primitive layer to restyle with real M3
  tokens, instead of hand-building every primitive (nav rail, dialog, chip)
  from raw HTML.
- Color system seeded once, then run through **Google's official
  `@material/material-color-utilities`** (HCT color space) at build time to
  generate the full tonal palette — not hand-picked hex values per role.

Every claim above was checked against a primary source (npm registry,
GitHub releases/issues, or the library's own docs) during this design
session — not taken from a search-engine summary at face value.

## Visual system

- **Seed color:** Quiet Graphite `#2B2620` — warm near-black, paired with
  warm bone/sand neutrals rather than pure grey (2026 "quiet luxury" trend,
  chosen over 3 other trend-grounded options after visual comparison).
- Full M3 tonal palette (primary/secondary/tertiary containers, surface tones)
  generated from that seed via material-color-utilities — light and dark
  schemes both required.
- Typography: two roles minimum — a body/UI face and a data/mono face for
  hex-like or numeric content (stats, dates). Exact faces chosen at
  implementation time via Google Fonts, avoiding default Inter-everywhere.
- Both light and dark themes required (system-preference aware), consistent
  with MUI's theming and this user's stated visual taste (rich, mixed-pigment
  tones — never flat/generic swatches).

## Navigation & structure

- **Desktop:** persistent M3-styled navigation rail (left) — built from a
  Base UI/shadcn `NavigationMenu`-style primitive, restyled to M3 rail spec
  (72dp width, icon + label, tonal indicator pill on the selected item).
- **Mobile:** M3-styled bottom navigation bar (not a hamburger menu) — same
  primitive, restyled to the bottom-nav layout at narrow widths.
- Section-to-section transitions use the View Transitions API.

### Sections

1. **Hero** — name, target positioning (Senior Manager, Analytics / Senior
   Manager, AI Strategy / CX Automation / Platform Strategy), one-line
   thesis balancing leadership + builder identity (per user: "both, roughly
   balanced").
2. **Experience/Impact** — quantified leadership track record, kept visually
   separate from the project grid so it reads as proven work, not a project.
3. **Projects** — grid of 7 projects (Firstbloc excluded, per standing
   preference), each an M3 card with a status chip and a status filter control.
4. **About** — bio + vertical timeline spanning **January 2026 to present**
   (the month after leaving Verizon in Dec 2025) plotting project milestones
   continuously through the current period. This is the gap-reframe
   mechanism — no explicit "gap" language anywhere on the site.
5. **Contact/footer** — email, LinkedIn, GitHub.

## Project inventory

| Project | Status | Started | Notes |
|---|---|---|---|
| Telecom Call Intelligence | Live | 2026-05-17 | v4.1.1 shipped 2026-06-11, 364 tests passing, executive deck |
| Clearspend | Prototype | 2026-06-10 | Kotlin/Android budget app (SMS bank parsing, Gemini receipt parsing), no deployment found |
| PulseGuard AI | In Progress | 2026-06-14 | Human-copilot telecom CX platform; Phase-0 pivot merged to master 2026-09-10 |
| SignalHarvest AI | Live | 2026-08-25 | 5-agent lead-intel pipeline; CFPB tool folded in as a component, not a separate card |
| Shanti News | Live | 2026-09-08 | Verified, low-anxiety Indian news app, deployed on Render, github.com/vindon/shanti-news |
| RAG Portfolio | Live | 2026-09-07 | 5 deployed RAG apps, live at rag-portfolio-web.vercel.app |

Status taxonomy: **Live / In Progress / Prototype / Archived** (4-state, shown
as a small badge on each card). Start dates are real (git first-commit dates,
or file creation dates where a project predates its git repo) — the About
timeline plots these directly, spanning Jan 2026–present.

## Content

Sourced from `~/Downloads/Vinoth_Nataraj_CV_Senior Manager.pdf` (Jul 2026),
LinkedIn (linkedin.com/in/vinothnataraj), and GitHub (github.com/vindon).
Real copy — hero thesis, experience bullets, About bio — is written out in
full in the implementation plan's data-layer task, not left as placeholder.

## Hosting

**Vercel**, chosen after a 3-way comparison (Vercel / Cloudflare Pages /
GitHub Pages) — and a natural fit now that the framework is Next.js (Vercel's
own framework): zero-config builds, automatic preview deployments per push,
free tier sufficient for a personal site, easy custom-domain + free SSL.

Domain registration (`vinothnataraj.com`) is separate from hosting and not yet
done — needs a registrar (e.g. Namecheap, Cloudflare Registrar, Porkbun), then
DNS pointed at Vercel.

## Out of scope

- CMS/blog — no dynamic content roadmap was requested. Next.js is used here
  purely as a static/SSG site, no server-rendered or dynamic routes needed.
- Firstbloc content/branding — explicitly excluded from this site.
