"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Activity,
  FileSearch,
  FlaskConical,
  Headphones,
  Landmark,
  Layers,
  Megaphone,
  ShieldAlert,
  ShieldCheck,
  ShoppingBag,
} from "lucide-react";
import { fetchHealth } from "@/lib/api";

const BANKING_NAV = [
  { href: "/", label: "Dispute Queue", icon: Activity },
  { href: "/benchmarks", label: "Model & RSI Lab", icon: FlaskConical },
  { href: "/audit", label: "Governance & Audit", icon: FileSearch },
] as const;

const TELECOM_NAV = [
  { href: "/telecom", label: "Call QA Queue", icon: Headphones },
  { href: "/telecom/benchmarks", label: "Model & RSI Lab", icon: FlaskConical },
  { href: "/telecom/audit", label: "Governance & Audit", icon: FileSearch },
] as const;

const INSURANCE_NAV = [
  { href: "/insurance", label: "FNOL Claims", icon: ShieldAlert },
  { href: "/insurance/benchmarks", label: "Model & Tokenomics", icon: FlaskConical },
  { href: "/insurance/audit", label: "Governance & Audit", icon: FileSearch },
] as const;

export function TopNav() {
  const pathname = usePathname();
  const isTelecom = pathname.startsWith("/telecom");
  const isInsurance = pathname.startsWith("/insurance");
  const navItems = isInsurance ? INSURANCE_NAV : isTelecom ? TELECOM_NAV : BANKING_NAV;
  const [apiState, setApiState] = useState<"checking" | "live" | "mock" | "down">("checking");

  useEffect(() => {
    let active = true;
    fetchHealth()
      .then((res) => {
        if (!active) return;
        setApiState(res.live_ready ? "live" : "mock");
      })
      .catch(() => {
        if (!active) return;
        setApiState("down");
      });
    return () => {
      active = false;
    };
  }, []);

  const badge =
    apiState === "live"
      ? { label: "API Live · OpenRouter Ready", cls: "bg-emerald-500/15 text-emerald-200 border-emerald-400/30" }
      : apiState === "mock"
        ? { label: "API Online · Deterministic Mode", cls: "bg-amber-500/15 text-amber-200 border-amber-400/30" }
        : apiState === "down"
          ? { label: "API Offline (:8000)", cls: "bg-rose-500/15 text-rose-200 border-rose-400/30" }
          : { label: "Connecting…", cls: "bg-slate-700 text-slate-300 border-slate-600" };

  return (
    <header className="sticky top-0 z-30 border-b border-slate-800 bg-slate-950 text-white">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <div className="flex flex-wrap items-center gap-5">
          <Link
            href={isInsurance ? "/insurance" : isTelecom ? "/telecom" : "/"}
            className="flex items-center gap-2.5 rounded-md focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400"
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-sky-500/20 text-sky-300 ring-1 ring-sky-400/40">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <span className="block text-sm font-semibold tracking-tight text-white">
                {isInsurance
                  ? "Insurance FNOL Desk"
                  : isTelecom
                    ? "Telecom Call QA"
                    : "Banking Dispute Handler"}
              </span>
              <span className="block text-[11px] leading-none text-slate-400">
                {isInsurance
                  ? "Isolated Claims, ISO & SIU Domain"
                  : isTelecom
                    ? "Isolated QA, Churn & CPNI Domain"
                    : "Isolated 12 CFR Part 1005 Domain"}
              </span>
            </div>
          </Link>

          <div
            role="group"
            aria-label="Domain switcher"
            className="inline-flex rounded-lg border border-slate-700 bg-slate-900 p-0.5 text-xs font-medium"
          >
            <Link
              href="/"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                !isTelecom && !isInsurance
                  ? "bg-sky-600 text-white"
                  : "text-slate-300 hover:text-white"
              }`}
            >
              <Landmark className="h-3.5 w-3.5" aria-hidden="true" />
              Banking
            </Link>
            <Link
              href="/telecom"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                isTelecom ? "bg-sky-600 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              <Headphones className="h-3.5 w-3.5" aria-hidden="true" />
              Telecom
            </Link>
            <Link
              href="/insurance"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                isInsurance ? "bg-sky-600 text-white" : "text-slate-300 hover:text-white"
              }`}
            >
              <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
              Insurance
            </Link>
            <Link
              href="/packs/retail"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                pathname.startsWith("/packs/retail")
                  ? "bg-sky-600 text-white"
                  : "text-slate-300 hover:text-white"
              }`}
            >
              <ShoppingBag className="h-3.5 w-3.5" aria-hidden="true" />
              Retail
            </Link>
            <Link
              href="/packs/marketing"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                pathname.startsWith("/packs/marketing")
                  ? "bg-sky-600 text-white"
                  : "text-slate-300 hover:text-white"
              }`}
            >
              <Megaphone className="h-3.5 w-3.5" aria-hidden="true" />
              Marketing
            </Link>
            <Link
              href="/architecture"
              className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                pathname.startsWith("/architecture")
                  ? "bg-sky-600 text-white"
                  : "text-slate-300 hover:text-white"
              }`}
            >
              <Layers className="h-3.5 w-3.5" aria-hidden="true" />
              Matrix
            </Link>
            <Link
              href="/discovery"
              className={`flex items-center gap-1 rounded px-2 py-1 text-xs font-medium transition-colors ${
                pathname.startsWith("/discovery")
                  ? "bg-sky-500/20 text-sky-200 ring-1 ring-sky-400/40"
                  : "text-slate-300 hover:text-white"
              }`}
            >
              Discovery
            </Link>
          </div>

          <nav aria-label="Domain navigation" className="flex items-center gap-1">
            {navItems.map(({ href, label, icon: Icon }) => {
              const isActive =
                href === "/"
                  ? pathname === "/" || pathname.startsWith("/disputes")
                  : href === "/telecom"
                    ? pathname === "/telecom" ||
                      (pathname.startsWith("/telecom/") &&
                        !pathname.startsWith("/telecom/benchmarks") &&
                        !pathname.startsWith("/telecom/audit"))
                    : href === "/insurance"
                      ? pathname === "/insurance" ||
                        (pathname.startsWith("/insurance/") &&
                          !pathname.startsWith("/insurance/benchmarks") &&
                          !pathname.startsWith("/insurance/audit"))
                      : pathname.startsWith(href);
              return (
                <Link
                  key={href}
                  href={href}
                  aria-current={isActive ? "page" : undefined}
                  className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-sky-400 ${
                    isActive
                      ? "bg-slate-800 text-white"
                      : "text-slate-300 hover:bg-slate-900 hover:text-white"
                  }`}
                >
                  <Icon className="h-4 w-4" aria-hidden="true" />
                  <span>{label}</span>
                </Link>
              );
            })}
          </nav>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs font-medium ${badge.cls}`}
        >
          <span className="h-1.5 w-1.5 rounded-full bg-current" aria-hidden="true" />
          {badge.label}
        </span>
      </div>
    </header>
  );
}
