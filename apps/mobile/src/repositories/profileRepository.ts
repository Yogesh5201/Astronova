/**
 * LocalProfileRepository — profiles persisted as a single JSON array blob
 * (profiles are few and small, so one blob is simpler than per-record keys and
 * keeps list reads to a single storage hit).
 */
import { type StorageDriver, StorageKeys, serialize, deserialize } from '@/storage';
import type { Profile, NewProfileInput, ProfilePatch } from '@/models';
import { generateId } from '@/utils/id';
import type { ProfileRepository } from './types';

export class LocalProfileRepository implements ProfileRepository {
  constructor(private readonly driver: StorageDriver) {}

  private async readAll(): Promise<Profile[]> {
    return deserialize<Profile[]>(await this.driver.getItem(StorageKeys.profiles), []);
  }

  private async writeAll(list: Profile[]): Promise<void> {
    await this.driver.setItem(StorageKeys.profiles, serialize(list));
  }

  async list(): Promise<Profile[]> {
    const all = await this.readAll();
    // Most recently updated first.
    return all.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  }

  async get(id: string): Promise<Profile | null> {
    const all = await this.readAll();
    return all.find((p) => p.id === id) ?? null;
  }

  async create(input: NewProfileInput): Promise<Profile> {
    const now = new Date().toISOString();
    const profile: Profile = {
      id: generateId('prof'),
      name: input.name.trim(),
      birth: input.birth,
      notes: input.notes?.trim() || undefined,
      createdAt: now,
      updatedAt: now,
    };
    const all = await this.readAll();
    all.push(profile);
    await this.writeAll(all);
    return profile;
  }

  async update(id: string, patch: ProfilePatch): Promise<Profile> {
    const all = await this.readAll();
    const index = all.findIndex((p) => p.id === id);
    if (index < 0) throw new Error(`Profile not found: ${id}`);
    const current = all[index];
    const updated: Profile = {
      ...current,
      name: patch.name?.trim() ?? current.name,
      birth: patch.birth ?? current.birth,
      notes: patch.notes !== undefined ? patch.notes.trim() || undefined : current.notes,
      updatedAt: new Date().toISOString(),
    };
    all[index] = updated;
    await this.writeAll(all);
    return updated;
  }

  async delete(id: string): Promise<void> {
    const all = await this.readAll();
    await this.writeAll(all.filter((p) => p.id !== id));
  }
}
