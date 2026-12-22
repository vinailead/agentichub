import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { SectionHeading } from "./SectionHeading";

describe("SectionHeading", () => {
  it("renders the heading text as an h2", () => {
    render(<SectionHeading icon="work">Experience</SectionHeading>);
    expect(screen.getByRole("heading", { level: 2, name: "Experience" })).toBeInTheDocument();
  });
});
