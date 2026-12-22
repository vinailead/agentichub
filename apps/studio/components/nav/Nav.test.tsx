import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Nav } from "./Nav";

describe("Nav", () => {
  it("renders every non-hero nav item as a link", () => {
    render(<Nav activeId="hero" />);
    expect(screen.getByRole("link", { name: "Consulting" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Assessment" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Live ADLC Hub" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Experience" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Contact" })).toBeInTheDocument();
  });

  it("marks the active item with aria-current", () => {
    render(<Nav activeId="projects" />);
    expect(screen.getByRole("link", { name: "Projects" })).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("link", { name: "Experience" })).not.toHaveAttribute("aria-current");
  });
});
