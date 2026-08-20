/**
 * RepositoryProvider — supplies the app's Repositories through context.
 *
 * By default it builds local (AsyncStorage) repositories, but a caller can
 * inject any Repositories implementation (tests, or a future cloud backend),
 * which is the whole point of the seam.
 */
import React, { createContext, useContext, useMemo } from 'react';
import { createDefaultRepositories } from './factory';
import type { Repositories } from './types';

const RepositoryContext = createContext<Repositories | null>(null);

export interface RepositoryProviderProps {
  children: React.ReactNode;
  /** Inject repositories (tests / alternate backends). Defaults to local. */
  repositories?: Repositories;
}

export function RepositoryProvider({ children, repositories }: RepositoryProviderProps) {
  const repos = useMemo(() => repositories ?? createDefaultRepositories(), [repositories]);
  return <RepositoryContext.Provider value={repos}>{children}</RepositoryContext.Provider>;
}

export function useRepositories(): Repositories {
  const repos = useContext(RepositoryContext);
  if (!repos) {
    throw new Error('useRepositories must be used within a <RepositoryProvider>.');
  }
  return repos;
}
