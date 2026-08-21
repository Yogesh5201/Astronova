/**
 * Tiny defensive accessors for reading the *loose* interior of a validated
 * Astrova report. The envelope has already passed `validateReport`; the
 * chart/section interiors are intentionally untyped because the deterministic
 * engine owns those shapes. Everything here only *reads* what the engine
 * produced — it never computes or invents astrology.
 *
 * Kept local to the analysis feature so the framework is self-contained (it does
 * not depend on the legacy `reading/` feature, which folds into this one).
 */

export function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

export function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

export function str(value: unknown): string | undefined {
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}

export function num(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

/** First string found among the given keys of a record. */
export function pickStr(obj: Record<string, unknown> | null, keys: string[]): string | undefined {
  if (!obj) return undefined;
  for (const k of keys) {
    const v = str(obj[k]);
    if (v !== undefined) return v;
  }
  return undefined;
}

/** First finite number found among the given keys of a record. */
export function pickNum(obj: Record<string, unknown> | null, keys: string[]): number | undefined {
  if (!obj) return undefined;
  for (const k of keys) {
    const v = num(obj[k]);
    if (v !== undefined) return v;
  }
  return undefined;
}
