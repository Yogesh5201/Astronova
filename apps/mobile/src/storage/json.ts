/**
 * Safe JSON (de)serialization helpers for the storage layer.
 *
 * Reads never throw: a missing or corrupt value yields the provided fallback,
 * so a single bad record can't crash the app. Writes serialize compactly.
 */

export function serialize<T>(value: T): string {
  return JSON.stringify(value);
}

/** Parse `raw` as T, or return `fallback` if null/empty/corrupt. */
export function deserialize<T>(raw: string | null, fallback: T): T {
  if (raw == null || raw.length === 0) return fallback;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

/** Parse `raw` as T, or return null if null/empty/corrupt. */
export function deserializeOrNull<T>(raw: string | null): T | null {
  if (raw == null || raw.length === 0) return null;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return null;
  }
}
