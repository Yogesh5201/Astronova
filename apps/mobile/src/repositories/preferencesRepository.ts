/**
 * LocalPreferencesRepository — a single JSON blob, merged on update.
 */
import { type StorageDriver, StorageKeys, serialize, deserialize } from '@/storage';
import { type Preferences, type PreferencesPatch, DEFAULT_PREFERENCES } from '@/models';
import type { PreferencesRepository } from './types';

export class LocalPreferencesRepository implements PreferencesRepository {
  constructor(private readonly driver: StorageDriver) {}

  async get(): Promise<Preferences> {
    return deserialize<Preferences>(
      await this.driver.getItem(StorageKeys.preferences),
      DEFAULT_PREFERENCES,
    );
  }

  async update(patch: PreferencesPatch): Promise<Preferences> {
    const current = await this.get();
    const next: Preferences = { ...current, ...patch };
    await this.driver.setItem(StorageKeys.preferences, serialize(next));
    return next;
  }
}
