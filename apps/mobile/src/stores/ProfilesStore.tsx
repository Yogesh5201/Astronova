/**
 * ProfilesStore — the in-memory view of saved birth profiles, backed by the
 * ProfileRepository. Loads on mount; mutations update storage and local state.
 * Deleting a profile leaves its saved charts intact (each chart is a
 * self-contained snapshot), preserving history.
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { useRepositories } from '@/repositories';
import type { Profile, NewProfileInput, ProfilePatch } from '@/models';

interface ProfilesContextValue {
  profiles: Profile[];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  getProfile: (id: string) => Profile | undefined;
  createProfile: (input: NewProfileInput) => Promise<Profile>;
  updateProfile: (id: string, patch: ProfilePatch) => Promise<Profile>;
  deleteProfile: (id: string) => Promise<void>;
}

const ProfilesContext = createContext<ProfilesContextValue | null>(null);

export function ProfilesProvider({ children }: { children: React.ReactNode }) {
  const { profiles: repo } = useRepositories();
  const [profiles, setProfiles] = useState<Profile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setProfiles(await repo.list());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load profiles.');
    } finally {
      setLoading(false);
    }
  }, [repo]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const createProfile = useCallback(
    async (input: NewProfileInput) => {
      const created = await repo.create(input);
      await refresh();
      return created;
    },
    [repo, refresh],
  );

  const updateProfile = useCallback(
    async (id: string, patch: ProfilePatch) => {
      const updated = await repo.update(id, patch);
      await refresh();
      return updated;
    },
    [repo, refresh],
  );

  const deleteProfile = useCallback(
    async (id: string) => {
      await repo.delete(id);
      await refresh();
    },
    [repo, refresh],
  );

  const getProfile = useCallback(
    (id: string) => profiles.find((p) => p.id === id),
    [profiles],
  );

  const value = useMemo<ProfilesContextValue>(
    () => ({
      profiles,
      loading,
      error,
      refresh,
      getProfile,
      createProfile,
      updateProfile,
      deleteProfile,
    }),
    [profiles, loading, error, refresh, getProfile, createProfile, updateProfile, deleteProfile],
  );

  return <ProfilesContext.Provider value={value}>{children}</ProfilesContext.Provider>;
}

export function useProfiles(): ProfilesContextValue {
  const ctx = useContext(ProfilesContext);
  if (!ctx) throw new Error('useProfiles must be used within a <ProfilesProvider>.');
  return ctx;
}
