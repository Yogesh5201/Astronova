/**
 * ChartCalculator — the seam that lets the app calculate a chart from EITHER
 * the on-device engine (Chaquopy + Swiss Ephemeris, fully offline) or the
 * stateless HTTP API, without anything above it changing.
 *
 * This mirrors the project's existing swap-seam pattern (StorageDriver /
 * repository interfaces): screens, stores, and useCreateChart depend only on
 * this interface; the concrete implementation is chosen once, in ApiProvider.
 *
 * Both implementations MUST:
 *   - return the engine's frozen report envelope, validated with
 *     `@astrova/core` validateReport BEFORE returning (hard-fail, never
 *     fabricate);
 *   - surface every failure as an `ApiError` with one of the shared codes, so
 *     the UI renders offline and online failures identically.
 */
import type { AstrovaReport } from '@astrova/core';
import type { ChartRequest } from '@/contract';

/** Liveness/self-check result. `status: "ok"` means the source can calculate. */
export interface HealthStatus {
  status: string;
}

/** Which calculation source is active. Stored with each chart for provenance. */
export type CalculatorKind = 'http' | 'on-device';

export interface ChartCalculator {
  /** Discriminates the active source (e.g. to label the UI or a saved chart). */
  readonly kind: CalculatorKind;

  /**
   * A human-readable label for where calculation happens: the HTTP base URL,
   * or the sentinel `"on-device"`. Persisted on saved charts (ChartRecord
   * `apiBaseUrl`) so a chart records how it was produced.
   */
  getBaseUrl(): string;

  /** Confirm the source can calculate right now. Throws `ApiError` if not. */
  getHealth(signal?: AbortSignal): Promise<HealthStatus>;

  /**
   * Calculate a chart + full report for one birth moment and return the
   * contract-validated report envelope.
   * @throws ApiError on any input, engine, transport, or contract failure.
   */
  postChart(request: ChartRequest, signal?: AbortSignal): Promise<AstrovaReport>;
}
