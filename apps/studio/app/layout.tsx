import type { Metadata } from "next";
import { Geist_Mono, Schibsted_Grotesk } from "next/font/google";
import "./globals.css";

// Render.com uses PPNeueMontreal across headings, body, and UI.
// Schibsted Grotesk is the closest free Google Font fallback when PPNeueMontreal
// is not installed locally. Geist Mono replaces IBM Plex / Roboto Mono strictly
// for <code>/<pre> blocks and raw trace output.
const schibstedGrotesk = Schibsted_Grotesk({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-schibsted-grotesk",
});

const geistMono = Geist_Mono({
  subsets: ["latin"],
  weight: ["400", "500", "600"],
  variable: "--font-geist-mono",
});

export const metadata: Metadata = {
  title: "Vinoth Nataraj — AI Consultant, Architect & Builder",
  description:
    "AI Consultant taking enterprise workflows from scoping to audited production — built-in policy checks, cost tracking, and human sign-off. $54M annual cost-to-serve savings delivered at Verizon.",
  keywords: [
    "AI Consultant",
    "Enterprise AI Architecture",
    "AI Workflow Automation",
    "Governed AI Agents",
    "LLM Cost Optimization",
    "Human-in-the-Loop AI",
    "Vinoth Nataraj",
    "AgenticHub",
  ],
  authors: [{ name: "Vinoth Nataraj", url: "https://vinothnataraj.com" }],
  creator: "Vinoth Nataraj",
  metadataBase: new URL("https://vinothnataraj.com"),
  alternates: {
    canonical: "/",
  },
  robots: {
    index: true,
    follow: true,
    googleBot: {
      index: true,
      follow: true,
      "max-snippet": -1,
      "max-image-preview": "large",
      "max-video-preview": -1,
    },
  },
  openGraph: {
    title: "Vinoth Nataraj — AI Consultant, Architect & Builder",
    description:
      "Production AI workflows with built-in policy checks, cost tracking, and human sign-off — not fragile demos.",
    url: "https://vinothnataraj.com",
    siteName: "Vinoth Nataraj",
    locale: "en_US",
    type: "website",
  },
  twitter: {
    card: "summary_large_image",
    title: "Vinoth Nataraj — AI Consultant, Architect & Builder",
    description:
      "Production AI workflows with built-in policy checks, cost tracking, and human sign-off.",
  },
};

const STRUCTURED_DATA = {
  "@context": "https://schema.org",
  "@graph": [
    {
      "@type": "Person",
      name: "Vinoth Nataraj",
      jobTitle: "AI Consultant",
      url: "https://vinothnataraj.com",
      email: "mailto:vinoth.n@outlook.com",
      sameAs: [
        "https://www.linkedin.com/in/vinothnataraj",
        "https://github.com/vinailead/agentichub",
      ],
      knowsAbout: [
        "AI Consulting",
        "Enterprise AI Architecture",
        "Agentic AI Workflows",
        "LLM Evaluation & Cost Optimization",
        "Human-in-the-Loop Governance",
        "Retrieval-Augmented Generation",
      ],
    },
    {
      "@type": "ProfessionalService",
      name: "Vinoth Nataraj — AI Consulting",
      url: "https://vinothnataraj.com",
      description:
        "Workflow assessments, AI solution architecture, and production builds with built-in policy checks, cost tracking, and human sign-off.",
      provider: {
        "@type": "Person",
        name: "Vinoth Nataraj",
      },
      areaServed: "Worldwide",
    },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html
      lang="en"
      className={`${schibstedGrotesk.variable} ${geistMono.variable}`}
    >
      <head>
        <link
          rel="stylesheet"
          href="https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=block"
        />
        <script
          type="application/ld+json"
          dangerouslySetInnerHTML={{
            __html: JSON.stringify(STRUCTURED_DATA),
          }}
        />
      </head>
      <body>{children}</body>
    </html>
  );
}
