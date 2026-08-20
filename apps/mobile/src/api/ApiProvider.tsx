/**
 * ApiProvider — supplies a configured AstrovaApiClient through React context.
 *
 * The base URL comes in as a prop (wired from the user's saved preference at
 * the app root), so this layer stays decoupled from storage. The client is
 * memoized and only rebuilt when the base URL or timeout changes.
 */
import React, { createContext, useContext, useMemo } from 'react';
import { AstrovaApiClient } from './client';

const ApiContext = createContext<AstrovaApiClient | null>(null);

export interface ApiProviderProps {
  children: React.ReactNode;
  /** Effective base URL (defaults to app config when omitted). */
  baseUrl?: string;
  timeoutMs?: number;
}

export function ApiProvider({ children, baseUrl, timeoutMs }: ApiProviderProps) {
  const client = useMemo(
    () => new AstrovaApiClient({ baseUrl, timeoutMs }),
    [baseUrl, timeoutMs],
  );
  return <ApiContext.Provider value={client}>{children}</ApiContext.Provider>;
}

/** Access the configured API client. Must be used within <ApiProvider>. */
export function useApi(): AstrovaApiClient {
  const client = useContext(ApiContext);
  if (!client) {
    throw new Error('useApi must be used within an <ApiProvider>.');
  }
  return client;
}
