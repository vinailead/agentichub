"use client";

import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";
import { SectionHeading } from "@/components/SectionHeading";
import { EXPERIENCE_STATS } from "@/data/experience";

const STAT_ICONS = ["attach_money", "phone_disabled", "map", "analytics", "schedule"];

export function ExperienceSection() {
  return (
    <section id="experience" className="border-b border-border/70 py-12 md:py-14">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="mb-7 flex flex-col gap-2">
          <SectionHeading icon="work" className="mb-1">
            Enterprise Track Record
          </SectionHeading>
          <p className="max-w-2xl text-sm leading-relaxed text-muted-foreground sm:text-base">
            Over 13 years leading AI and analytics programs at enterprise scale
            — accountable for real P&amp;L savings, deflection targets, and
            human-in-the-loop quality gates.
          </p>
        </div>

        <dl className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {EXPERIENCE_STATS.map((stat, i) => {
            const iconName = STAT_ICONS[i];
            return (
              <motion.div
                key={stat.label}
                initial={{ opacity: 0, y: 12 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-80px" }}
                transition={{ duration: 0.35, delay: i * 0.04 }}
                className="plum-card flex flex-col gap-1.5 rounded-xl border border-border p-4"
              >
                {iconName && (
                  <Icon name={iconName} size={18} className="text-primary/80" />
                )}
                <dt className="font-display text-xl font-bold text-foreground sm:text-2xl">
                  {stat.value}
                </dt>
                <dd className="text-xs leading-snug text-muted-foreground">
                  {stat.label}
                </dd>
              </motion.div>
            );
          })}
        </dl>
      </div>
    </section>
  );
}
