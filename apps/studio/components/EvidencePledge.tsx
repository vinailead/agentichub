export function EvidencePledgeStamp() {
  return (
    <a
      href="#evidence-pledge"
      aria-label="Read the No-Hype Evidence-Only AI Pledge and Enterprise Standards"
      className="group inline-flex items-stretch overflow-hidden rounded-full border border-border bg-card text-left transition-colors hover:border-primary/60"
    >
      <span className="flex items-center bg-foreground px-3 py-1 font-sans text-[10px] font-semibold tracking-wider text-background uppercase transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
        Verified Standard
      </span>
      <span className="flex items-center gap-2 px-3 py-1 font-sans text-[11px] font-medium text-foreground">
        <span>No-Hype · Evidence-Only Pledge</span>
        <span className="text-primary" aria-hidden="true">
          ↓
        </span>
      </span>
    </a>
  );
}

const PLEDGE_PILLARS = [
  {
    code: "01",
    domain: "Assessment",
    headline: "Software First",
    detail:
      "Flags when standard software, rules, or existing workflows work better than AI. No forced AI adoption and no inflated ROI claims.",
  },
  {
    code: "02",
    domain: "Implementation",
    headline: "Shadow Testing First",
    detail:
      "Working systems tested against expert benchmarks, live evaluations, and clear cost estimates before going live.",
  },
  {
    code: "03",
    domain: "Governance",
    headline: "Standards-Aligned Oversight",
    detail:
      "Grounded in NIST AI RMF, ISO/IEC 42001, and established enterprise advisory practices—with human approvals and full audit logs.",
  },
  {
    code: "04",
    domain: "Security",
    headline: "Least-Privilege by Default",
    detail:
      "Aligned with OWASP Top 10 for LLM & Agentic Applications: read-only defaults, role-based MCP access, and no unapproved writes.",
  },
] as const;

const NAMED_STANDARDS = [
  "NIST AI RMF 1.0",
  "ISO/IEC 42001",
  "OWASP LLM & Agentic Top 10",
  "Enterprise Advisory & Engineering Standards",
] as const;

export function EvidencePledgeSection() {
  return (
    <section
      id="evidence-pledge"
      aria-labelledby="evidence-pledge-heading"
      className="border-t border-border/70 bg-muted/40"
    >
      <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
        <div className="flex flex-col justify-between gap-6 border-b border-border pb-8 lg:flex-row lg:items-end">
          <div className="max-w-3xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1 font-sans text-[11px] font-semibold tracking-wider text-foreground uppercase">
              <span className="inline-block h-2 w-2 rounded-full bg-primary" aria-hidden="true" />
              <span>No-Hype · Evidence-Only Pledge</span>
            </div>
            <h2
              id="evidence-pledge-heading"
              className="font-display text-2xl font-semibold tracking-tight text-foreground sm:text-3xl"
            >
              Factual enterprise architecture—zero speculative AI bluff.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-muted-foreground sm:text-base">
              This hub publishes only established, verifiable practices for AI assessment,
              implementation, governance, and security—grounded in recognized industry standards,
              enterprise advisory practices, and production engineering thought leadership. We never
              overpromise capabilities, disguise fragile demos as production systems, or misdirect
              on deterministic alternatives.
            </p>
          </div>

          <div className="shrink-0 rounded-2xl border border-border bg-card p-5 font-sans">
            <div className="flex items-center justify-between gap-6 border-b border-border pb-2 text-[10px] font-semibold tracking-widest text-primary uppercase">
              <span>Editorial Seal</span>
              <span>Active</span>
            </div>
            <p className="mt-2.5 text-sm font-semibold tracking-tight text-foreground">
              Evidence-Only AI Standard
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              No Hype · No Unverified Claims · Production-Grounded
            </p>
          </div>
        </div>

        <div className="mt-8 grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {PLEDGE_PILLARS.map((pillar) => (
            <div
              key={pillar.code}
              className="flex flex-col justify-between rounded-2xl border border-border bg-card p-5"
            >
              <div>
                <div className="flex items-center justify-between font-sans text-[11px] uppercase tabular-nums">
                  <span className="font-semibold text-primary">{pillar.code}</span>
                  <span className="text-muted-foreground">{pillar.domain}</span>
                </div>
                <h3 className="mt-2.5 text-sm font-semibold text-foreground">
                  {pillar.headline}
                </h3>
                <p className="mt-2 text-xs leading-relaxed text-muted-foreground">
                  {pillar.detail}
                </p>
              </div>
            </div>
          ))}
        </div>

        <div className="mt-8 flex flex-wrap items-center justify-between gap-4 border-t border-border pt-6 font-sans text-xs text-muted-foreground">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-foreground">Aligned with:</span>
            {NAMED_STANDARDS.map((std) => (
              <span
                key={std}
                className="rounded-full border border-border bg-card px-3 py-1 text-[11px] text-muted-foreground"
              >
                {std}
              </span>
            ))}
          </div>
          <a
            href="#framework"
            className="inline-flex items-center rounded-full bg-primary px-4 py-2 text-xs font-medium text-primary-foreground transition-opacity hover:opacity-90"
          >
            Start Assessment →
          </a>
        </div>
      </div>
    </section>
  );
}
