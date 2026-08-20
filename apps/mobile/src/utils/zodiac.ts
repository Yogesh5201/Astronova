/**
 * Zodiac reference data — the twelve rashis, mirroring the engine's
 * `vedic_math.RASHIS` table exactly (number, English, Sanskrit, glyph).
 *
 * This is display metadata only; it derives nothing and computes nothing.
 * The engine remains the sole source of truth for which sign a body occupies —
 * this table just lets the UI render a name/glyph for a value the engine
 * already produced.
 */

export interface ZodiacSign {
  /** 1-based sign number (1 = Aries … 12 = Pisces). */
  readonly number: number;
  readonly english: string;
  readonly sanskrit: string;
  /** Unicode astrological glyph (U+2648 … U+2653). */
  readonly glyph: string;
}

export const ZODIAC_SIGNS: readonly ZodiacSign[] = [
  { number: 1, english: 'Aries', sanskrit: 'Mesha', glyph: '♈' },
  { number: 2, english: 'Taurus', sanskrit: 'Vrishabha', glyph: '♉' },
  { number: 3, english: 'Gemini', sanskrit: 'Mithuna', glyph: '♊' },
  { number: 4, english: 'Cancer', sanskrit: 'Karka', glyph: '♋' },
  { number: 5, english: 'Leo', sanskrit: 'Simha', glyph: '♌' },
  { number: 6, english: 'Virgo', sanskrit: 'Kanya', glyph: '♍' },
  { number: 7, english: 'Libra', sanskrit: 'Tula', glyph: '♎' },
  { number: 8, english: 'Scorpio', sanskrit: 'Vrishchika', glyph: '♏' },
  { number: 9, english: 'Sagittarius', sanskrit: 'Dhanu', glyph: '♐' },
  { number: 10, english: 'Capricorn', sanskrit: 'Makara', glyph: '♑' },
  { number: 11, english: 'Aquarius', sanskrit: 'Kumbha', glyph: '♒' },
  { number: 12, english: 'Pisces', sanskrit: 'Meena', glyph: '♓' },
] as const;

const BY_KEY = new Map<string, ZodiacSign>();
for (const s of ZODIAC_SIGNS) {
  BY_KEY.set(String(s.number), s);
  BY_KEY.set(s.english.toLowerCase(), s);
  BY_KEY.set(s.sanskrit.toLowerCase(), s);
}

/**
 * Resolve a sign from a value the engine may emit — a 1-based number, an
 * English name, or a Sanskrit name (case-insensitive). Returns null for
 * anything unrecognized, so callers can degrade gracefully.
 */
export function resolveSign(
  value: string | number | null | undefined,
): ZodiacSign | null {
  if (value === null || value === undefined) return null;
  return BY_KEY.get(String(value).trim().toLowerCase()) ?? null;
}
