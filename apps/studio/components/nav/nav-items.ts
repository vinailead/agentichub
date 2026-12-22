export interface NavItem {
  id: string;
  label: string;
}

export const NAV_ITEMS: NavItem[] = [
  { id: "hero", label: "Home" },
  { id: "benchmarks", label: "Benchmarks" },
  { id: "architecture", label: "Architecture" },
  { id: "projects", label: "Projects" },
  { id: "experience", label: "Experience" },
  { id: "contact", label: "Contact" },
];
