import { describe, it, expect } from "vitest";
import { render } from "@testing-library/react";
import { Icon } from "./icon";

describe("Icon", () => {
  it("renders the material symbol ligature name", () => {
    const { container } = render(<Icon name="work" />);
    expect(container.textContent).toBe("work");
    expect(container.querySelector(".material-symbols-rounded")).toBeInTheDocument();
  });
});
