/**
 * API client configuration.
 *
 * The base URL is seeded from app config (app.json → expo.extra.apiBaseUrl).
 * At runtime the user can override it in Settings; that saved value is passed
 * explicitly into the client via ApiProvider, so this module only provides the
 * initial default and URL normalization.
 */
import Constants from 'expo-constants';

/** Path prefix for versioned endpoints (mirrors apps/api config.API_V1_PREFIX). */
export const API_V1_PREFIX = '/api/v1';

/** Default per-request timeout. Chart calculation is fast, but allow headroom. */
export const DEFAULT_TIMEOUT_MS = 60_000; // Increased to 60s to allow Render cold starts

/** Used only if app config carries no apiBaseUrl. */
export const FALLBACK_BASE_URL = 'http://127.0.0.1:8000';

/** Trim whitespace and any trailing slashes so path joins are predictable. */
export function normalizeBaseUrl(url: string): string {
  return url.trim().replace(/\/+$/, '');
}

/** Basic sanity check for a user-entered base URL (http/https + host). */
export function isPlausibleBaseUrl(url: string): boolean {
  return /^https?:\/\/[^\s/]+/i.test(url.trim());
}

/** The base URL baked into app config, normalized. */
export function configuredBaseUrl(): string {
  const extra = (Constants.expoConfig?.extra ?? {}) as { apiBaseUrl?: unknown };
  const raw =
    typeof extra.apiBaseUrl === 'string' && extra.apiBaseUrl.length > 0
      ? extra.apiBaseUrl
      : FALLBACK_BASE_URL;
  return normalizeBaseUrl(raw);
}
