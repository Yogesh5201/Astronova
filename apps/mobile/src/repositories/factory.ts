/**
 * Repository factory — the single place that binds repository interfaces to a
 * concrete storage backend. Swapping persistence (e.g. to a cloud-sync driver)
 * happens HERE and nowhere else.
 */
import { type StorageDriver, AsyncStorageDriver } from '@/storage';
import { LocalProfileRepository } from './profileRepository';
import { LocalChartRepository } from './chartRepository';
import { LocalPreferencesRepository } from './preferencesRepository';
import { LocalConversationRepository } from './conversationRepository';
import type { Repositories } from './types';

/** Build repositories over an explicit driver (used by tests / alt backends). */
export function createLocalRepositories(driver: StorageDriver): Repositories {
  return {
    profiles: new LocalProfileRepository(driver),
    charts: new LocalChartRepository(driver),
    preferences: new LocalPreferencesRepository(driver),
    conversations: new LocalConversationRepository(driver),
  };
}

/** The app default: local repositories over on-device AsyncStorage. */
export function createDefaultRepositories(): Repositories {
  return createLocalRepositories(new AsyncStorageDriver());
}
