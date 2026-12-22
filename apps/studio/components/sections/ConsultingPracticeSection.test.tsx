import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ConsultingPracticeSection } from "./ConsultingPracticeSection";

describe("ConsultingPracticeSection", () => {
  it("renders all three engagement tracks with their deliverables", () => {
    render(<ConsultingPracticeSection />);
    expect(screen.getByText("Workflow & AI Value Assessment")).toBeInTheDocument();
    expect(screen.getByText("Architecture & Solution Selection")).toBeInTheDocument();
    expect(screen.getByText("Hands-On Build & Production Handoff")).toBeInTheDocument();
  });
});
