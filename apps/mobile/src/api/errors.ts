/**
 * A single, uniform error type for every API failure — whether it originated
 * on the server (the `{ error: { code, message, details? } }` envelope) or on
 * the client (network down, timeout, cancelled, or a 200 body that failed the
 * report contract). Screens can render any failure the same way via
 * `error.describe()`.
 */

/** Server-side error codes (mirrors apps/api README's status/code table). */
export type ServerErrorCode =
  | 'validation_error'
  | 'invalid_birth_data'
  | 'timezone_resolution_failed'
  | 'engine_unavailable'
  | 'ephemeris_data_missing'
  | 'ephemeris_precision_unavailable'
  | 'calculation_failed'
  | 'chart_validation_failed'
  | 'report_contract_failed'
  | 'configuration_error'
  | 'engine_error'
  | 'internal_error';

/** Client-side (transport / integrity) error codes. */
export type ClientErrorCode =
  | 'network_error'
  | 'timeout'
  | 'cancelled'
  | 'invalid_response'
  | 'contract_mismatch'
  | 'http_error';

export type ApiErrorCode = ServerErrorCode | ClientErrorCode;

const TITLES: Record<ApiErrorCode, string> = {
  validation_error: 'Please check the birth details',
  invalid_birth_data: 'Please check the birth details',
  timezone_resolution_failed: 'Time zone not recognized',
  engine_unavailable: 'Calculation engine unavailable',
  ephemeris_data_missing: 'Ephemeris data not installed',
  ephemeris_precision_unavailable: 'Precision unavailable',
  calculation_failed: 'Calculation failed',
  chart_validation_failed: 'Calculation failed',
  report_contract_failed: 'Calculation failed',
  configuration_error: 'Server configuration error',
  engine_error: 'Calculation failed',
  internal_error: 'Something went wrong on the server',
  network_error: 'Cannot reach the server',
  timeout: 'The request timed out',
  cancelled: 'Request cancelled',
  invalid_response: 'Unexpected server response',
  contract_mismatch: 'Unexpected report format',
  http_error: 'Request failed',
};

export interface ErrorDescription {
  title: string;
  message: string;
  canRetry: boolean;
}

export class ApiError extends Error {
  readonly code: ApiErrorCode;
  /** HTTP status, or null for purely client-side failures. */
  readonly status: number | null;
  /** Server-provided per-field problems (422) or contract problems; shape not relied upon. */
  readonly details?: unknown;
  /** Whether retrying might plausibly succeed (transient / server-side). */
  readonly retryable: boolean;

  constructor(
    code: ApiErrorCode,
    message: string,
    status: number | null,
    details?: unknown,
    cause?: unknown,
  ) {
    super(message);
    this.name = 'ApiError';
    this.code = code;
    this.status = status;
    this.details = details;
    this.retryable =
      code === 'network_error' ||
      code === 'timeout' ||
      (status != null && status >= 500);
    if (cause !== undefined) {
      (this as { cause?: unknown }).cause = cause;
    }
    // Restore prototype chain (transpilation of built-in subclassing).
    Object.setPrototypeOf(this, ApiError.prototype);
  }

  /** UI-friendly title/message/retryability for error surfaces. */
  describe(): ErrorDescription {
    return {
      title: TITLES[this.code] ?? 'Something went wrong',
      message: this.message,
      canRetry: this.retryable,
    };
  }
}

export function isApiError(value: unknown): value is ApiError {
  return value instanceof ApiError;
}

/** Build an ApiError from a non-2xx response body (the uniform error envelope). */
export function apiErrorFromResponse(status: number, body: unknown): ApiError {
  if (body && typeof body === 'object' && 'error' in body) {
    const err = (body as { error?: unknown }).error;
    if (err && typeof err === 'object') {
      const e = err as { code?: unknown; message?: unknown; details?: unknown };
      const code = typeof e.code === 'string' ? (e.code as ApiErrorCode) : 'http_error';
      const message =
        typeof e.message === 'string' && e.message.length > 0
          ? e.message
          : `Request failed with status ${status}.`;
      return new ApiError(code, message, status, e.details);
    }
  }
  return new ApiError('http_error', `Request failed with status ${status}.`, status, body);
}
