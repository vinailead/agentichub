import { describe, it, expect } from "vitest";
import { selectMostVisible } from "./active-section";

describe("selectMostVisible", () => {
  it("returns the id with the highest visibility ratio", () => {
    expect(selectMostVisible({ hero: 0.1, experience: 0.8, projects: 0.3 })).toBe("experience");
  });

  it("returns null when every ratio is zero", () => {
    expect(selectMostVisible({ hero: 0, experience: 0 })).toBeNull();
  });

  it("returns null for an empty map", () => {
    expect(selectMostVisible({})).toBeNull();
  });
});
