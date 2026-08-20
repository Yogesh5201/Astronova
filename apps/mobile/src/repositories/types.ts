/**
 * Repository interfaces — the contract the UI and stores depend on.
 *
 * These describe WHAT persistence operations exist, never HOW they're stored.
 * Local (AsyncStorage-backed) implementations ship today; a cloud-sync backend
 * can later implement the SAME interfaces and be injected via the repository
 * factory / provider, with zero changes to stores or screens.
 */
import type {
  Profile,
  NewProfileInput,
  ProfilePatch,
  ChartRecord,
  ChartSummary,
  SaveChartInput,
  Preferences,
  PreferencesPatch,
} from '@/models';

export interface ProfileRepository {
  list(): Promise<Profile[]>;
  get(id: string): Promise<Profile | null>;
  create(input: NewProfileInput): Promise<Profile>;
  update(id: string, patch: ProfilePatch): Promise<Profile>;
  delete(id: string): Promise<void>;
}

export interface ChartRepository {
  /** Lightweight list entries for the home screen. */
  listSummaries(): Promise<ChartSummary[]>;
  /** Full record (loads the stored report blob). */
  get(id: string): Promise<ChartRecord | null>;
  save(input: SaveChartInput): Promise<ChartRecord>;
  delete(id: string): Promise<void>;
  /** Cascade delete when a profile is removed. */
  deleteByProfile(profileId: string): Promise<void>;
}

export interface PreferencesRepository {
  get(): Promise<Preferences>;
  update(patch: PreferencesPatch): Promise<Preferences>;
}

/** The full set of repositories the app is wired with. */
export interface Repositories {
  profiles: ProfileRepository;
  charts: ChartRepository;
  preferences: PreferencesRepository;
}
