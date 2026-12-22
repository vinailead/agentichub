// Google's own Material Symbols icon font, loaded in app/layout.tsx —
// replaces lucide-react (whose glyph style reads as a generic "AI app"
// default) with Google's actual icon design language.
export function Icon({
  name,
  size = 20,
  className = "",
}: {
  name: string;
  size?: number;
  className?: string;
}) {
  return (
    <span
      aria-hidden
      className={`material-symbols-rounded select-none ${className}`}
      style={{ fontSize: size, lineHeight: 1 }}
    >
      {name}
    </span>
  );
}
