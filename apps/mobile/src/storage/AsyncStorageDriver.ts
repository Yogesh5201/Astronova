/**
 * AsyncStorageDriver — the default StorageDriver, backed by
 * @react-native-async-storage/async-storage (on-device, unencrypted KV store).
 *
 * This is the ONLY module that imports AsyncStorage directly. Everything else
 * depends on the StorageDriver interface, so replacing this with a different
 * backend is a one-line change in the repository factory.
 */
import AsyncStorage from '@react-native-async-storage/async-storage';
import type { StorageDriver } from './StorageDriver';

export class AsyncStorageDriver implements StorageDriver {
  getItem(key: string): Promise<string | null> {
    return AsyncStorage.getItem(key);
  }

  setItem(key: string, value: string): Promise<void> {
    return AsyncStorage.setItem(key, value);
  }

  removeItem(key: string): Promise<void> {
    return AsyncStorage.removeItem(key);
  }

  async getAllKeys(): Promise<string[]> {
    const keys = await AsyncStorage.getAllKeys();
    return [...keys];
  }

  async multiGet(keys: string[]): Promise<Array<[string, string | null]>> {
    const pairs = await AsyncStorage.multiGet(keys);
    return pairs.map(([k, v]) => [k, v ?? null]);
  }

  multiRemove(keys: string[]): Promise<void> {
    return AsyncStorage.multiRemove(keys);
  }
}
