"use client";

import { motion } from "motion/react";
import { NAV_ITEMS } from "./nav-items";

export function Nav({ activeId }: { activeId: string }) {
  return (
    <nav
      aria-label="Primary"
      className="fixed inset-x-0 top-0 z-50 border-b border-border/80 bg-background/85 backdrop-blur-md"
    >
      <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3 sm:px-6">
        <a
          href="#hero"
          className="group flex shrink-0 items-center gap-2.5 text-sm font-medium text-foreground"
        >
          <span className="flex h-7 w-7 items-center justify-center rounded-md border border-primary/40 bg-primary/15 font-sans tabular-nums text-xs font-semibold text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
            VN
          </span>
          <span className="hidden font-display font-semibold tracking-tight sm:inline">
            Vinoth Nataraj
          </span>
        </a>

        <ul className="flex items-center gap-1 overflow-x-auto">
          {NAV_ITEMS.filter((item) => item.id !== "hero").map((item) => {
            const isActive = item.id === activeId;
            return (
              <li key={item.id} className="relative">
                <a
                  href={`#${item.id}`}
                  aria-current={isActive ? "page" : undefined}
                  className={`relative flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium whitespace-nowrap transition-colors sm:text-sm ${
                    isActive
                      ? "border-transparent text-foreground"
                      : "border-transparent text-muted-foreground hover:border-border hover:bg-card hover:text-foreground"
                  }`}
                >
                  {item.id === "benchmarks" && (
                    <span
                      aria-hidden="true"
                      className="render-live-dot h-1.5 w-1.5 shrink-0 rounded-full bg-primary"
                    />
                  )}
                  {item.label}
                  {isActive && (
                    <motion.span
                      layoutId="nav-active"
                      className="absolute inset-0 -z-10 rounded-full border border-primary/45 bg-primary/15"
                      transition={{ type: "spring", stiffness: 420, damping: 34 }}
                    />
                  )}
                </a>
              </li>
            );
          })}
        </ul>
      </div>
    </nav>
  );
}
