/**
 * Storage key namespacing.
 *
 * Every key is prefixed with `astrova:v{N}` where N is the storage SCHEMA
 * version. Bumping the schema version is the migration strategy: a new version
 * uses fresh keys, and a migration step (if needed) can read the old namespace
 * and transform it. Keeping keys centralized here prevents collisions and makes
 * the on-device layout auditable.
 */
export const STORAGE_NAMESPACE = 'astrova';
export const STORAGE_SCHEMA_VERSION = 1;

const PREFIX = `${STORAGE_NAMESPACE}:v${STORAGE_SCHEMA_VERSION}`;

export const StorageKeys = {
  /** Single blob: user preferences. */
  preferences: `${PREFIX}:preferences`,

  /** Single blob: the array of saved birth profiles (few, small). */
  profiles: `${PREFIX}:profiles`,

  /** Single blob: array of lightweight chart summaries (the home list). */
  chartIndex: `${PREFIX}:charts:index`,
  /** Per-chart blob: the full report record (large; loaded on demand). */
  chartItem: (id: string): string => `${PREFIX}:charts:item:${id}`,
  /** Prefix used to find all per-chart item keys. */
  chartItemPrefix: `${PREFIX}:charts:item:`,

  /** Single blob: array of lightweight conversation summaries (the Ask Astrova list). */
  conversationIndex: `${PREFIX}:conversations:index`,
  /** Per-conversation blob: the full thread with messages (loaded on demand). */
  conversationItem: (id: string): string => `${PREFIX}:conversations:item:${id}`,
  /** Prefix used to find all per-conversation item keys. */
  conversationItemPrefix: `${PREFIX}:conversations:item:`,
} as const;

/** True if a key belongs to the current schema namespace. */
export function isCurrentNamespace(key: string): boolean {
  return key.startsWith(`${PREFIX}:`);
}
