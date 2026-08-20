/**
 * Preferences — small, local app settings.
 *
 * `apiBaseUrl: null` means "use the app-config default"; a string overrides it
 * (set in Settings, e.g. a LAN address for a physical device). Kept deliberately
 * minimal — no invented product settings.
 */
import type { ChartOptionsInput } from '@/contract';

export interface Preferences {
  /** null = use app-config default; otherwise the user's override. */
  apiBaseUrl: string | null;
  /** Optional default calculation options (reserved; not surfaced in v1 UI). */
  defaultOptions?: ChartOptionsInput | null;
}

export const DEFAULT_PREFERENCES: Preferences = {
  apiBaseUrl: null,
  defaultOptions: null,
};

export type PreferencesPatch = Partial<Preferences>;
