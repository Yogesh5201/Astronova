/**
 * OfflineEngineClient — a ChartCalculator backed by the on-device Python engine
 * (Chaquopy + Swiss Ephemeris) instead of HTTP. It is a drop-in peer of
 * AstrovaApiClient: same interface, same ApiError codes, same contract
 * validation — so useCreateChart, the stores, and every screen are unchanged.
 *
 * It performs NO astrology in JS. It marshals birth data to the native bridge,
 * receives the engine's frozen report envelope, validates it against the
 * contract (hard-fail, never fabricate), and returns it. All numbers come from
 * the same deterministic engine that the server runs — just executed locally.
 */
import { validateReport, type AstrovaReport } from '@astrova/core';
import type { ChartRequest } from '@/contract';
import { ApiError, type ApiErrorCode } from '@/api/errors';
import type { ChartCalculator, HealthStatus } from '@/api/types';
import { getNativeEngine } from './AstrovaEngineNative';

/** Sentinel base URL recorded on charts produced without any server. */
export const ON_DEVICE_BASE_URL = 'on-device';

interface EngineWrapperOk {
  ok: true;
  report: unknown;
}
interface EngineWrapperErr {
  ok: false;
  error?: { code?: unknown; message?: unknown };
}
type EngineWrapper = EngineWrapperOk | EngineWrapperErr;

function throwIfAborted(signal?: AbortSignal): void {
  if (signal?.aborted) {
    throw new ApiError('cancelled', 'The calculation was cancelled.', null);
  }
}

function parseWrapper(raw: string): EngineWrapper | null {
  try {
    const value = JSON.parse(raw) as unknown;
    if (value && typeof value === 'object' && 'ok' in value) {
      return value as EngineWrapper;
    }
    return null;
  } catch {
    return null;
  }
}

/** Map the bridge's `{code,message}` onto an ApiError (codes already match). */
function toApiError(wrapper: EngineWrapperErr): ApiError {
  const err = wrapper.error ?? {};
  const code: ApiErrorCode =
    typeof err.code === 'string' ? (err.code as ApiErrorCode) : 'engine_error';
  const message =
    typeof err.message === 'string' && err.message.length > 0
      ? err.message
      : 'The on-device engine reported a failure.';
  // status is null: this is a local computation, not an HTTP exchange.
  return new ApiError(code, message, null);
}

export class OfflineEngineClient implements ChartCalculator {
  readonly kind = 'on-device' as const;

  getBaseUrl(): string {
    return ON_DEVICE_BASE_URL;
  }

  async getHealth(signal?: AbortSignal): Promise<HealthStatus> {
    throwIfAborted(signal);
    const engine = getNativeEngine();
    if (!engine) {
      throw new ApiError(
        'engine_unavailable',
        'The on-device calculation engine is not available in this build.',
        null,
      );
    }
    const parsed = parseWrapper(await engine.probe());
    throwIfAborted(signal);
    if (parsed && parsed.ok) {
      return { status: 'ok' };
    }
    throw parsed && !parsed.ok
      ? toApiError(parsed)
      : new ApiError('engine_unavailable', 'The engine self-check failed.', null);
  }

  async postChart(request: ChartRequest, signal?: AbortSignal): Promise<AstrovaReport> {
    throwIfAborted(signal);
    const engine = getNativeEngine();
    if (!engine) {
      throw new ApiError(
        'engine_unavailable',
        'The on-device calculation engine is not available in this build.',
        null,
      );
    }

    const birthJson = JSON.stringify(request.birth);
    const optionsJson = request.options ? JSON.stringify(request.options) : '';

    let raw: string;
    try {
      raw = await engine.calculateReport(birthJson, optionsJson);
    } catch (cause) {
      // A thrown native error is unexpected (the Kotlin module is total — it
      // returns an {"ok":false,...} wrapper for every failure it can foresee).
      // If one still escapes, surface its real message instead of a generic
      // line, so the on-screen card names the actual cause rather than leaving
      // the user (and us) guessing.
      const detail =
        cause instanceof Error && cause.message
          ? ` (${cause.message})`
          : typeof cause === 'string' && cause.length > 0
            ? ` (${cause})`
            : '';
      throw new ApiError(
        'calculation_failed',
        `The on-device engine failed to run.${detail}`,
        null,
        undefined,
        cause,
      );
    }

    throwIfAborted(signal);

    const parsed = parseWrapper(raw);
    if (!parsed) {
      throw new ApiError(
        'invalid_response',
        'The engine returned a result that could not be read.',
        null,
      );
    }
    if (!parsed.ok) {
      throw toApiError(parsed);
    }

    // Same contract gate as the HTTP client: never trust a drifted report.
    const problems = validateReport(parsed.report);
    if (problems.length > 0) {
      throw new ApiError(
        'contract_mismatch',
        'The engine returned a report that does not match the expected format.',
        null,
        problems,
      );
    }
    return parsed.report as AstrovaReport;
  }
}

/** Convenience factory (parallels createApiClient). */
export function createOfflineEngineClient(): OfflineEngineClient {
  return new OfflineEngineClient();
}
