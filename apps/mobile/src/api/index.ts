/**
 * API layer barrel.
 *   import { useApi, ApiError, isApiError } from '@/api';
 */
export {
  API_V1_PREFIX,
  DEFAULT_TIMEOUT_MS,
  FALLBACK_BASE_URL,
  normalizeBaseUrl,
  isPlausibleBaseUrl,
  configuredBaseUrl,
} from './config';
export {
  ApiError,
  isApiError,
  apiErrorFromResponse,
  type ApiErrorCode,
  type ServerErrorCode,
  type ClientErrorCode,
  type ErrorDescription,
} from './errors';
export {
  AstrovaApiClient,
  createApiClient,
  type ApiClientOptions,
  type HealthStatus,
} from './client';
export type { ChartCalculator, CalculatorKind } from './types';
export { ApiProvider, useApi, type ApiProviderProps } from './ApiProvider';
