export function EvidencePledgeStamp() {
  return (
    <a
      href="#evidence-pledge"
      aria-label="Read the No-Hype Evidence-Only AI Pledge and Enterprise Standards"
      className="group inline-flex items-stretch border border-foreground/80 bg-card text-left transition-colors hover:border-primary"
    >
      <span className="flex items-center bg-foreground px-2.5 py-1.5 font-sans text-[10px] font-semibold tracking-wider text-background uppercase transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
        Verified Standard
      </span>
      <span className="flex items-center gap-2 px-3 py-1.5 font-sans text-[11px] font-medium text-foreground">
        <span>NO-HYPE · EVIDENCE-ONLY PLEDGE</span>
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
  "Enterprise Advisory & Engineering Thought Leadership",
] as const;

export function EvidencePledgeSection() {
  return (
    <section
      id="evidence-pledge"
      aria-labelledby="evidence-pledge-heading"
      className="border-t border-[#E3E3E3] bg-[#F5F5F5]"
    >
      <div className="mx-auto max-w-[1280px] px-6 py-14">
        {/* Top Stamp + Pledge Statement */}
        <div className="flex flex-col justify-between gap-6 border-b border-[#E3E3E3] pb-8 lg:flex-row lg:items-end">
          <div className="max-w-3xl">
            <div className="mb-4 inline-flex items-center gap-2 border border-[#0C0C0C] bg-[#FFFFFF] px-3 py-1 font-mono text-[11px] font-semibold tracking-wider text-[#0C0C0C] uppercase">
              <span className="inline-block h-2 w-2 bg-[#8A05FF]" aria-hidden="true" />
              <span>No-Hype · Evidence-Only Pledge</span>
            </div>
            <h2
              id="evidence-pledge-heading"
              className="text-2xl font-semibold tracking-tight text-[#0C0C0C] sm:text-3xl"
            >
              Factual enterprise architecture—zero speculative AI bluff.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-[#4D4D4D] sm:text-base">
              This hub publishes only established, verifiable practices for AI assessment,
              implementation, governance, and security—grounded in recognized industry standards,
              enterprise advisory practices, and production engineering thought leadership. We never
              overpromise capabilities, disguise fragile demos as production systems, or misdirect
              on deterministic alternatives.
            </p>
          </div>

          {/* Crisp Architectural Seal */}
          <div className="shrink-0 border-2 border-[#0C0C0C] bg-[#FFFFFF] p-4 font-mono">
            <div className="flex items-center justify-between gap-6 border-b border-[#E3E3E3] pb-2 text-[10px] font-semibold tracking-widest text-[#581CCB] uppercase">
              <span>Editorial Seal</span>
              <span>Active</span>
            </div>
            <p className="mt-2 text-xs font-bold tracking-tight text-[#0C0C0C] uppercase">
              Evidence-Only AI Standard
            </p>
            <p className="mt-1 text-[11px] text-[#6B6B6B]">
              No Hype · No Unverified Claims · Production-Grounded
            </p>
          </div>
        </div>

        {/* 4-Pillar Factual Commitment Grid */}
        <div className="mt-8 grid grid-cols-1 divide-y divide-[#E3E3E3] border border-[#E3E3E3] bg-[#FFFFFF] md:grid-cols-2 lg:grid-cols-4 lg:divide-x lg:divide-y-0">
          {PLEDGE_PILLARS.map((pillar) => (
            <div key={pillar.code} className="flex flex-col justify-between p-5">
              <div>
                <div className="flex items-center justify-between font-mono text-[11px] uppercase">
                  <span className="font-semibold text-[#8A05FF]">{pillar.code}</span>
                  <span className="text-[#6B6B6B]">{pillar.domain}</span>
                </div>
                <h3 className="mt-2.5 text-sm font-semibold text-[#0C0C0C]">{pillar.headline}</h3>
                <p className="mt-2 text-xs leading-relaxed text-[#4D4D4D]">{pillar.detail}</p>
              </div>
            </div>
          ))}
        </div>

        {/* Grounded Standards Bar + Direct Next Step */}
        <div className="mt-6 flex flex-wrap items-center justify-between gap-4 border-t border-[#E3E3E3] pt-5 font-mono text-[11px] text-[#6B6B6B]">
          <div className="flex flex-wrap items-center gap-2">
            <span className="font-semibold text-[#0C0C0C] uppercase">Aligned With:</span>
            {NAMED_STANDARDS.map((std) => (
              <span
                key={std}
                className="border border-[#E3E3E3] bg-[#FFFFFF] px-2 py-0.5 text-[#4D4D4D]"
              >
                {std}
              </span>
            ))}
          </div>
          <div className="flex items-center gap-4">
            <span>Vinoth Nataraj · Enterprise AI Solutions Architecture</span>
            <a
              href="#framework"
              className="bg-foreground px-3 py-1.5 font-sans text-[11px] font-medium text-background transition-colors hover:bg-primary hover:text-primary-foreground"
            >
              Start Assessment →
            </a>
          </div>
        </div>
      </div>
    </section>
  );
}
