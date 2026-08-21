/**
 * ApiProvider — supplies the app's ChartCalculator through React context.
 *
 * It auto-selects the calculation source ONCE, here, so nothing above it has
 * to care where numbers come from:
 *   1. an explicit `calculator` prop (tests inject a fake);
 *   2. the on-device engine (Chaquopy + Swiss Ephemeris) when this build
 *      includes the native module — fully offline, no server;
 *   3. otherwise the stateless HTTP API client (Expo Go, simulators, or any
 *      build without the native module).
 *
 * The base URL prop is wired from the user's saved preference at the app root,
 * so this layer stays decoupled from storage. The value is memoized and only
 * rebuilt when its inputs change.
 */
import React, { createContext, useContext, useMemo } from 'react';
import { AstrovaApiClient } from './client';
import type { ChartCalculator } from './types';
import { OfflineEngineClient, isOnDeviceEngineAvailable } from '@/engine';

const ApiContext = createContext<ChartCalculator | null>(null);

export interface ApiProviderProps {
  children: React.ReactNode;
  /** Effective base URL for the HTTP client (defaults to app config). */
  baseUrl?: string;
  timeoutMs?: number;
  /**
   * Inject a specific calculator (tests, or to force a source). When given, it
   * takes precedence over auto-selection.
   */
  calculator?: ChartCalculator;
}

export function ApiProvider({ children, baseUrl, timeoutMs, calculator }: ApiProviderProps) {
  const client = useMemo<ChartCalculator>(() => {
    if (calculator) return calculator;
    // Prefer the fully-offline on-device engine when this build ships it.
    if (isOnDeviceEngineAvailable()) return new OfflineEngineClient();
    // Fall back to the networked API (dev, Expo Go, non-Chaquopy builds).
    return new AstrovaApiClient({ baseUrl, timeoutMs });
  }, [calculator, baseUrl, timeoutMs]);
  return <ApiContext.Provider value={client}>{children}</ApiContext.Provider>;
}

/** Access the active ChartCalculator. Must be used within <ApiProvider>. */
export function useApi(): ChartCalculator {
  const client = useContext(ApiContext);
  if (!client) {
    throw new Error('useApi must be used within an <ApiProvider>.');
  }
  return client;
}
