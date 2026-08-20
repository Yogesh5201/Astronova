/**
 * StorageDriver — the low-level persistence seam.
 *
 * This is intentionally a tiny async key/value contract (a subset of the
 * AsyncStorage surface). Repositories are written ONLY against this interface,
 * never against a concrete backend, so the entire persistence engine can be
 * swapped — AsyncStorage today; SQLite, MMKV, or a cloud-synced driver later —
 * without touching repositories, stores, or UI.
 *
 * All values are opaque strings; repositories own (de)serialization.
 */
export interface StorageDriver {
  getItem(key: string): Promise<string | null>;
  setItem(key: string, value: string): Promise<void>;
  removeItem(key: string): Promise<void>;
  /** All keys currently present (used for maintenance/migrations/diagnostics). */
  getAllKeys(): Promise<string[]>;
  /** Batched read; each pair is [key, value|null]. */
  multiGet(keys: string[]): Promise<Array<[string, string | null]>>;
  /** Batched delete. */
  multiRemove(keys: string[]): Promise<void>;
}
