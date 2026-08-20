/**
 * PreferencesStore — loads user preferences and derives the EFFECTIVE API base
 * URL (the user's override, or the app-config default). This value is read by
 * the app root to configure ApiProvider, so it must live above it in the tree.
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { configuredBaseUrl, normalizeBaseUrl } from '@/api';
import { useRepositories } from '@/repositories';
import { type Preferences, type PreferencesPatch, DEFAULT_PREFERENCES } from '@/models';

interface PreferencesContextValue {
  preferences: Preferences;
  /** True once preferences have been loaded from storage. */
  ready: boolean;
  /** The base URL the API client should use right now. */
  effectiveApiBaseUrl: string;
  /** Set (or clear, with null) the API base-URL override. */
  setApiBaseUrl: (url: string | null) => Promise<void>;
  update: (patch: PreferencesPatch) => Promise<void>;
}

const PreferencesContext = createContext<PreferencesContextValue | null>(null);

export function PreferencesProvider({ children }: { children: React.ReactNode }) {
  const { preferences: repo } = useRepositories();
  const [preferences, setPreferences] = useState<Preferences>(DEFAULT_PREFERENCES);
  const [ready, setReady] = useState(false);

  useEffect(() => {
    let active = true;
    repo
      .get()
      .then((p) => {
        if (active) setPreferences(p);
      })
      .catch(() => {
        // Corrupt/absent preferences fall back to defaults — never block boot.
      })
      .finally(() => {
        if (active) setReady(true);
      });
    return () => {
      active = false;
    };
  }, [repo]);

  const update = useCallback(
    async (patch: PreferencesPatch) => {
      const next = await repo.update(patch);
      setPreferences(next);
    },
    [repo],
  );

  const setApiBaseUrl = useCallback(
    async (url: string | null) => {
      const value = url && url.trim().length > 0 ? normalizeBaseUrl(url) : null;
      await update({ apiBaseUrl: value });
    },
    [update],
  );

  const effectiveApiBaseUrl = useMemo(
    () => preferences.apiBaseUrl ?? configuredBaseUrl(),
    [preferences.apiBaseUrl],
  );

  const value = useMemo<PreferencesContextValue>(
    () => ({ preferences, ready, effectiveApiBaseUrl, setApiBaseUrl, update }),
    [preferences, ready, effectiveApiBaseUrl, setApiBaseUrl, update],
  );

  return <PreferencesContext.Provider value={value}>{children}</PreferencesContext.Provider>;
}

export function usePreferences(): PreferencesContextValue {
  const ctx = useContext(PreferencesContext);
  if (!ctx) throw new Error('usePreferences must be used within a <PreferencesProvider>.');
  return ctx;
}
