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
    "Workflow assessments, AI solution architecture, and production builds grounded in reusable frontier LLM and open-source engineering frameworks.",
  metadataBase: new URL("https://vinothnataraj.com"),
  openGraph: {
    title: "Vinoth Nataraj — AI Consultant, Architect & Builder",
    description:
      "I help teams identify where AI actually pays off, choose the right architecture, and ship it to production.",
    url: "https://vinothnataraj.com",
    siteName: "Vinoth Nataraj",
    type: "website",
  },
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
      </head>
      <body>{children}</body>
    </html>
  );
}
