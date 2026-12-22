import { DiscoveryWorkbenchClient } from "@/components/DiscoveryWorkbenchClient";

export const metadata = {
  title: "FDE Discovery Workbench · AgenticHub",
  description:
    "Two-pass LangGraph spec-driven discovery outputting atomic workflow decomposition, FMEA, spec.md, and starter eval_set.json.",
};

export default function DiscoveryPage() {
  return <DiscoveryWorkbenchClient />;
}
