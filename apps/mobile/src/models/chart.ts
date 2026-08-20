/**
 * SavedChart models + a defensive summary extractor.
 *
 * A saved chart stores the FULL report envelope verbatim (never re-derived or
 * trimmed — the engine is the source of truth). Alongside it we keep a small
 * `ChartSummary` for the list UI so the home screen can render without loading
 * every full report. Summary preview fields (asc/moon/sun sign names) are read
 * from the already-computed report; nothing astrological is invented here.
 */
import type { AstrovaReport, BirthDataInput, ChartOptionsInput } from '@/contract';

/** The full persisted record. */
export interface ChartRecord {
  id: string;
  profileId: string;
  profileName: string;
  /** Human label, e.g. "Natal chart". */
  label: string;
  createdAt: string; // ISO
  /** Snapshot of the birth data used (decoupled from later profile edits). */
  birth: BirthDataInput;
  /** Options passed to the calculation (null/undefined = engine defaults). */
  options?: ChartOptionsInput | null;
  /** Provenance: which API base URL computed it. */
  apiBaseUrl?: string;
  /** The frozen report envelope, exactly as returned by the engine. */
  report: AstrovaReport;
}

/** Lightweight list entry (the on-device chart index). */
export interface ChartSummary {
  id: string;
  profileId: string;
  profileName: string;
  label: string;
  createdAt: string;
  ascendantSign?: string;
  moonSign?: string;
  sunSign?: string;
}

/** What the caller supplies to persist a new chart. */
export interface SaveChartInput {
  profileId: string;
  profileName: string;
  label: string;
  birth: BirthDataInput;
  options?: ChartOptionsInput | null;
  apiBaseUrl?: string;
  report: AstrovaReport;
}

// --- defensive readers over the (validated but loosely-typed) report ------- //

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' ? (value as Record<string, unknown>) : null;
}

function signNameOf(node: unknown): string | undefined {
  const obj = asRecord(node);
  const sign = obj && asRecord(obj.sign);
  const name = sign?.name;
  return typeof name === 'string' ? name : undefined;
}

function planetSign(report: AstrovaReport, wanted: 'sun' | 'moon'): string | undefined {
  const chart = asRecord(report.chart);
  const planets = chart?.planets;
  if (!Array.isArray(planets)) return undefined;
  for (const entry of planets) {
    const p = asRecord(entry);
    if (!p) continue;
    const identity = [p.body_id, p.display, p.name]
      .filter((x): x is string => typeof x === 'string')
      .map((x) => x.toLowerCase());
    if (identity.some((id) => id === wanted)) {
      return signNameOf(p);
    }
  }
  return undefined;
}

/** Build the list summary for a chart record (all preview fields optional). */
export function summarize(record: ChartRecord): ChartSummary {
  const chart = asRecord(record.report.chart);
  return {
    id: record.id,
    profileId: record.profileId,
    profileName: record.profileName,
    label: record.label,
    createdAt: record.createdAt,
    ascendantSign: signNameOf(chart?.ascendant),
    moonSign: planetSign(record.report, 'moon'),
    sunSign: planetSign(record.report, 'sun'),
  };
}
