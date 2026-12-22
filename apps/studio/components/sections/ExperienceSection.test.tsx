import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { ExperienceSection } from "./ExperienceSection";

describe("ExperienceSection", () => {
  it("renders each impact stat value and label", () => {
    render(<ExperienceSection />);
    expect(screen.getByText("$27M")).toBeInTheDocument();
    expect(screen.getByText(/annual cost-to-serve savings delivered at verizon/i)).toBeInTheDocument();
    expect(screen.getByText("$5B+")).toBeInTheDocument();
    expect(screen.getByText("$400M")).toBeInTheDocument();
  });

  it("omits resume-style employer job cards", () => {
    render(<ExperienceSection />);
    expect(screen.queryByText(/CClyticX Services/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Senior Manager, Product Dev\/Mgmt/i)).not.toBeInTheDocument();
  });
});
