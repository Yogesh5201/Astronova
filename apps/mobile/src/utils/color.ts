/**
 * Tiny color helpers. Kept dependency-free and defensive: any unparseable
 * input falls back to the original string so a bad value can never crash a
 * render (it just renders as-is).
 */

/** Parse `#RGB`, `#RGBA`, `#RRGGBB`, or `#RRGGBBAA` into [r,g,b,a]. */
function parseHex(hex: string): [number, number, number, number] | null {
  let h = hex.trim();
  if (h.startsWith('#')) h = h.slice(1);
  if (h.length === 3 || h.length === 4) {
    h = h
      .split('')
      .map((c) => c + c)
      .join('');
  }
  if (h.length !== 6 && h.length !== 8) return null;
  const int = Number.parseInt(h, 16);
  if (Number.isNaN(int)) return null;
  if (h.length === 6) {
    return [(int >> 16) & 255, (int >> 8) & 255, int & 255, 1];
  }
  return [
    (int >>> 24) & 255,
    (int >> 16) & 255,
    (int >> 8) & 255,
    Math.round(((int & 255) / 255) * 100) / 100,
  ];
}

/**
 * Return `color` rendered at `alpha` (0..1) as an `rgba()` string.
 * Accepts hex colors; passes through any non-hex value unchanged.
 */
export function withAlpha(color: string, alpha: number): string {
  const parsed = parseHex(color);
  if (!parsed) return color;
  const a = Math.max(0, Math.min(1, alpha));
  const [r, g, b] = parsed;
  return `rgba(${r}, ${g}, ${b}, ${a})`;
}
