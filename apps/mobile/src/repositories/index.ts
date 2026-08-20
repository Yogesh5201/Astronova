/**
 * Repositories barrel.
 *   import { useRepositories, RepositoryProvider } from '@/repositories';
 */
export type {
  ProfileRepository,
  ChartRepository,
  PreferencesRepository,
  Repositories,
} from './types';
export { LocalProfileRepository } from './profileRepository';
export { LocalChartRepository } from './chartRepository';
export { LocalPreferencesRepository } from './preferencesRepository';
export { createLocalRepositories, createDefaultRepositories } from './factory';
export {
  RepositoryProvider,
  useRepositories,
  type RepositoryProviderProps,
} from './RepositoryProvider';
