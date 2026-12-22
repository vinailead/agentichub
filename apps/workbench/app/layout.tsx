import type { Metadata } from "next";
import { TopNav } from "@/components/TopNav";
import "./globals.css";

export const metadata: Metadata = {
  title: "Banking Dispute Handler — Enterprise Reg-E Workbench",
  description:
    "Full-stack Regulation E (12 CFR Part 1005) dispute investigation platform with SSE multi-agent execution, Independent Compliance Checker, and atomic HITL ledger posting.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <TopNav />
        <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">{children}</main>
      </body>
    </html>
  );
}
