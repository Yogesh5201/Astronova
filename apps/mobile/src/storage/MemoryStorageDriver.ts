/**
 * MemoryStorageDriver — an in-memory StorageDriver.
 *
 * Used as a safe fallback and for tests. It implements the exact same contract
 * as AsyncStorageDriver, which both proves the seam is honest and lets logic be
 * exercised without a native module present.
 */
import type { StorageDriver } from './StorageDriver';

export class MemoryStorageDriver implements StorageDriver {
  private readonly store = new Map<string, string>();

  async getItem(key: string): Promise<string | null> {
    return this.store.has(key) ? (this.store.get(key) as string) : null;
  }

  async setItem(key: string, value: string): Promise<void> {
    this.store.set(key, value);
  }

  async removeItem(key: string): Promise<void> {
    this.store.delete(key);
  }

  async getAllKeys(): Promise<string[]> {
    return [...this.store.keys()];
  }

  async multiGet(keys: string[]): Promise<Array<[string, string | null]>> {
    return keys.map((k) => [k, this.store.has(k) ? (this.store.get(k) as string) : null]);
  }

  async multiRemove(keys: string[]): Promise<void> {
    for (const k of keys) this.store.delete(k);
  }
}
