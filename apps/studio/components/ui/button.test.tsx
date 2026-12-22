import { describe, it, expect } from "vitest";
import { render, screen } from "@testing-library/react";
import { Button } from "./button";

describe("Button", () => {
  it("renders a plain button with text content", () => {
    render(<Button>Click me</Button>);
    const button = screen.getByRole("button", { name: /click me/i });
    expect(button).toBeInTheDocument();
    expect(button.textContent).toBe("Click me");
  });

  it("renders with default variant styling", () => {
    render(<Button>Default</Button>);
    const button = screen.getByRole("button");
    expect(button).toHaveClass("bg-primary", "text-primary-foreground");
  });

  it("renders with outline variant styling", () => {
    render(<Button variant="outline">Outline</Button>);
    const button = screen.getByRole("button");
    expect(button).toHaveClass("border-border", "bg-background");
  });

  it("renders an asChild link button with proper styling", () => {
    render(
      <Button asChild>
        <a href="#test">Link Button</a>
      </Button>
    );
    const link = screen.getByRole("link", { name: /link button/i });
    expect(link).toBeInTheDocument();
    expect(link).toHaveAttribute("href", "#test");
    expect(link).toHaveClass("bg-primary", "text-primary-foreground");
  });

  it("renders an asChild outline link button", () => {
    render(
      <Button asChild variant="outline">
        <a href="#test">Outline Link</a>
      </Button>
    );
    const link = screen.getByRole("link", { name: /outline link/i });
    expect(link).toHaveClass("border-border", "bg-background");
  });
});
