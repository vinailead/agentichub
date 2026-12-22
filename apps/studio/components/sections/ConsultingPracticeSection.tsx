"use client";

import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { SectionHeading } from "@/components/SectionHeading";
import { ACCENT_STYLES } from "@/lib/accent-styles";
import { ENGAGEMENT_TRACKS } from "@/data/consulting";

export function ConsultingPracticeSection() {
  return (
    <section id="practice" className="border-b border-border/70 py-16 md:py-20">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
      <div className="mb-10 flex flex-col justify-between gap-4 md:flex-row md:items-end">
        <div>
          <SectionHeading icon="strategy" className="mb-3">
            How I Work With Clients
          </SectionHeading>
          <p className="max-w-2xl text-base leading-relaxed text-muted-foreground">
            Every engagement starts with the business workflow, not a model demo.
            Hire me for a focused assessment, an architecture blueprint, or an
            end-to-end production build.
          </p>
        </div>
        <span className="font-sans tabular-nums text-xs uppercase tracking-wider text-muted-foreground">
          Fixed-scope or fractional advisory
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        {ENGAGEMENT_TRACKS.map((track, i) => {
          const style = ACCENT_STYLES[track.accent];
          return (
            <motion.article
              key={track.id}
              initial={{ opacity: 0, y: 16 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, margin: "-80px" }}
              transition={{ duration: 0.45, delay: i * 0.08 }}
              className={`plum-card flex flex-col justify-between rounded-2xl border border-t-2 border-border p-6 transition-shadow hover:shadow-lg ${style.border}`}
            >
              <div className="flex flex-col gap-4">
                <div className="flex items-center justify-between gap-2">
                  <span className="font-sans tabular-nums text-xs font-medium tracking-wider text-muted-foreground uppercase">
                    {track.phase}
                  </span>
                  <span className="rounded-full border border-border bg-background px-2.5 py-0.5 font-sans tabular-nums text-[11px] text-foreground">
                    {track.duration}
                  </span>
                </div>

                <div className="flex items-start gap-3">
                  <span
                    className={`mt-0.5 flex h-9 w-9 shrink-0 items-center justify-center rounded-lg ${style.chip}`}
                  >
                    <Icon name={track.icon} size={20} />
                  </span>
                  <h3 className="font-display text-lg font-semibold leading-snug text-foreground">
                    {track.title}
                  </h3>
                </div>

                <p className="text-sm leading-relaxed text-muted-foreground">
                  {track.summary}
                </p>

                <div className="rounded-xl border border-border/70 bg-background/70 p-3.5">
                  <p className="mb-2 font-sans tabular-nums text-[11px] font-medium tracking-wider text-muted-foreground uppercase">
                    What you get
                  </p>
                  <ul className="space-y-2 text-xs leading-relaxed text-foreground">
                    {track.deliverables.map((item) => (
                      <li key={item} className="flex items-start gap-2">
                        <Icon
                          name="check"
                          size={15}
                          className="mt-0.5 shrink-0 text-primary"
                        />
                        <span>{item}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              <p className="mt-5 border-t border-border/70 pt-4 text-xs text-muted-foreground">
                <span className="font-medium text-foreground">Best for:</span>{" "}
                {track.bestFor}
              </p>
            </motion.article>
          );
        })}
      </div>
      </div>
    </section>
  );
}
