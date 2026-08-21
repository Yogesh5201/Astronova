/**
 * AstrovaApiClient — the only place the app talks HTTP to the stateless API.
 *
 * Responsibilities:
 *   - Build requests to GET /health and POST /api/v1/charts.
 *   - Enforce a timeout and support external cancellation (screen unmount).
 *   - Normalize every failure into a single `ApiError`.
 *   - Defensively validate a 200 chart response against the frozen report
 *     contract (@astrova/core `validateReport`) BEFORE returning it, so the
 *     UI and local storage never trust a report that drifted from the contract.
 *     This upholds the project rule: hard-fail, never fabricate.
 */
import { validateReport, type AstrovaReport } from '@astrova/core';
import type { ChartRequest } from '@/contract';
import {
  API_V1_PREFIX,
  DEFAULT_TIMEOUT_MS,
  configuredBaseUrl,
  normalizeBaseUrl,
} from './config';
import { ApiError, apiErrorFromResponse } from './errors';
import type { ChartCalculator, HealthStatus } from './types';

/** Re-exported so existing imports of HealthStatus from the client still work. */
export type { HealthStatus } from './types';

export interface ApiClientOptions {
  /** Overrides the app-config base URL (e.g. the user's Settings value). */
  baseUrl?: string;
  /** Per-request timeout in ms. */
  timeoutMs?: number;
  /** Injectable fetch (used by tests). Defaults to global fetch. */
  fetchImpl?: typeof fetch;
}

type HttpMethod = 'GET' | 'POST';

export class AstrovaApiClient implements ChartCalculator {
  /** Discriminates this as the networked (HTTP) calculation source. */
  readonly kind = 'http' as const;

  private baseUrl: string;
  private readonly timeoutMs: number;
  private readonly fetchImpl: typeof fetch;

  constructor(options: ApiClientOptions = {}) {
    this.baseUrl = normalizeBaseUrl(options.baseUrl ?? configuredBaseUrl());
    this.timeoutMs = options.timeoutMs ?? DEFAULT_TIMEOUT_MS;
    this.fetchImpl = options.fetchImpl ?? fetch;
  }

  getBaseUrl(): string {
    return this.baseUrl;
  }

  setBaseUrl(url: string): void {
    this.baseUrl = normalizeBaseUrl(url);
  }

  /** Liveness probe. Never touches the engine server-side. */
  async getHealth(signal?: AbortSignal): Promise<HealthStatus> {
    const body = await this.request('GET', '/health', undefined, signal);
    if (
      !body ||
      typeof body !== 'object' ||
      typeof (body as { status?: unknown }).status !== 'string'
    ) {
      throw new ApiError('invalid_response', 'Unexpected health response.', 200);
    }
    return body as HealthStatus;
  }

  /**
   * Calculate a chart + full report for one birth moment.
   * @throws ApiError on any transport, server, or contract failure.
   */
  
  async postAsk(request: { structured_chart: any; message: string; history?: any[] }, signal?: AbortSignal): Promise<string> {
    const body = await this.request('POST', `${API_V1_PREFIX}/ask`, request, signal) as any;
    return body.response;
  }

  async postInterpret(request: { structured_chart: any; topic: string }, signal?: AbortSignal): Promise<string> {
    const body = await this.request('POST', `${API_V1_PREFIX}/interpret`, request, signal) as any;
    return body.response;
  }

  async postChart(request: ChartRequest, signal?: AbortSignal): Promise<AstrovaReport> {
    const body = await this.request('POST', `${API_V1_PREFIX}/charts`, request, signal);
    const problems = validateReport(body);
    if (problems.length > 0) {
      throw new ApiError(
        'contract_mismatch',
        'The server returned a report that does not match the expected format.',
        200,
        problems,
      );
    }
    return body as AstrovaReport;
  }

  private async request(
    method: HttpMethod,
    path: string,
    jsonBody: unknown,
    externalSignal?: AbortSignal,
  ): Promise<unknown> {
    const url = `${this.baseUrl}${path}`;
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), this.timeoutMs);

    const onExternalAbort = () => controller.abort();
    if (externalSignal) {
      if (externalSignal.aborted) controller.abort();
      else externalSignal.addEventListener('abort', onExternalAbort);
    }

    let response: Response;
    try {
      response = await this.fetchImpl(url, {
        method,
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: jsonBody !== undefined ? JSON.stringify(jsonBody) : undefined,
        signal: controller.signal,
      });
    } catch (cause) {
      if (controller.signal.aborted) {
        if (externalSignal?.aborted) {
          throw new ApiError('cancelled', 'The request was cancelled.', null, undefined, cause);
        }
        throw new ApiError(
          'timeout',
          `The request timed out after ${Math.round(this.timeoutMs / 1000)}s. Is the server running?`,
          null,
          undefined,
          cause,
        );
      }
      throw new ApiError(
        'network_error',
        'Could not reach the Astrova server. Check your connection and the API address in Settings.',
        null,
        undefined,
        cause,
      );
    } finally {
      clearTimeout(timer);
      if (externalSignal) externalSignal.removeEventListener('abort', onExternalAbort);
    }

    const text = await response.text();
    let parsed: unknown;
    if (text.length > 0) {
      try {
        parsed = JSON.parse(text);
      } catch {
        parsed = undefined;
      }
    }

    if (!response.ok) {
      throw apiErrorFromResponse(response.status, parsed);
    }
    if (parsed === undefined) {
      throw new ApiError(
        'invalid_response',
        'The server response could not be read as JSON.',
        response.status,
      );
    }
    return parsed;
  }
}

/** Convenience factory. */
export function createApiClient(options?: ApiClientOptions): AstrovaApiClient {
  return new AstrovaApiClient(options);
}
