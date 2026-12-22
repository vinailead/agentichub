"use client";

import { motion } from "motion/react";
import { Icon } from "@/components/ui/icon";

export function SectionHeading({
  icon,
  children,
  className = "mb-10",
}: {
  icon: string;
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.45 }}
      className={`flex items-center gap-3 ${className}`}
    >
      <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-primary/15 text-primary">
        <Icon name={icon} size={22} />
      </span>
      <h2 className="font-display text-2xl font-semibold tracking-tight text-foreground sm:text-3xl">
        {children}
      </h2>
    </motion.div>
  );
}
