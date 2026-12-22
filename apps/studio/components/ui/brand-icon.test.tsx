import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { BrandIcon } from "./brand-icon";

describe("BrandIcon", () => {
  it("renders an svg with a path for a known brand", () => {
    const { container } = render(<BrandIcon name="github" />);
    expect(container.querySelector("svg")).toBeInTheDocument();
    expect(container.querySelector("path")).toBeInTheDocument();
  });
});
