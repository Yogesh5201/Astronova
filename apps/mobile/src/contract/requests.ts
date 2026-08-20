/**
 * Request types for the Astrova API — an exact mirror of the server's Pydantic
 * schemas (apps/api/app/schemas/birth.py + charts.py), which in turn mirror the
 * engine's own parameters. The RESPONSE shape is NOT redeclared here: it is the
 * frozen report envelope owned by @astrova/core (re-exported from ./index).
 *
 * Option vocabularies (sections / vargas / node-aspect keys) are owned by the
 * engine. They are duplicated here only as UI-facing constants; the server
 * re-validates every request against the engine's authoritative lists, so a
 * drift here can never cause the engine to compute something invalid — it just
 * means the app is briefly out of date. Keep these in sync with:
 *   - services/ephemeris/astrova_ephemeris/report.py  (DERIVED_SECTIONS)
 *   - services/ephemeris/astrova_ephemeris/vargas.py  (SHODASAVARGA)
 *   - services/ephemeris/astrova_ephemeris/aspects.py (NODE_ASPECT_EXTRA)
 */
import type { DerivedSection } from '@astrova/core';

/** How precisely the birth time is known (affects downstream interpretation). */
export type TimeAccuracy = 'exact' | 'approximate' | 'unknown';

/**
 * Birth moment + place. Mirrors `BirthDataIn` (extra fields are rejected by the
 * server). Ranges reflect the server's validators; the client also validates
 * before sending (see utils/validation) to give instant, offline feedback.
 */
export interface BirthDataInput {
  year: number; // 1..9999
  month: number; // 1..12
  day: number; // 1..31
  hour: number; // 0..23
  minute: number; // 0..59
  second?: number; // 0..59, default 0
  latitude: number; // -90..90
  longitude: number; // -180..180
  iana_timezone: string; // e.g. "Asia/Kolkata"; min length 1
  time_accuracy?: TimeAccuracy; // default "exact"
  place_label?: string | null; // free-text, max 200
  fold?: 0 | 1; // DST fold disambiguation, default 0
}

/** The 16 divisional charts (Shodasavarga), in classical order. */
export const SHODASAVARGA_CHARTS = [
  'D1', 'D2', 'D3', 'D4', 'D7', 'D9', 'D10', 'D12',
  'D16', 'D20', 'D24', 'D27', 'D30', 'D40', 'D45', 'D60',
] as const;
export type VargaChart = (typeof SHODASAVARGA_CHARTS)[number];

/** Rahu/Ketu aspect conventions. `seventh_only` is the conservative default. */
export const NODE_ASPECT_CHOICES = ['seventh_only', 'five_seven_nine', 'none'] as const;
export type NodeAspects = (typeof NODE_ASPECT_CHOICES)[number];
export const DEFAULT_NODE_ASPECTS: NodeAspects = 'seventh_only';

/** Dasha depth: 0 = none, up to 3 nested levels. Server default is 2. */
export const DASHA_LEVELS = [0, 1, 2, 3] as const;
export type DashaLevels = (typeof DASHA_LEVELS)[number];
export const DEFAULT_DASHA_LEVELS: DashaLevels = 2;

/**
 * Optional calculation knobs, each a pass-through to an engine parameter.
 * Every field is optional; omit the whole object to accept engine defaults
 * (which compute ALL derived sections — gochara degrades to unavailable on a
 * natal-only report).
 */
export interface ChartOptionsInput {
  /** Subset of derived sections to compute. Omit for all. */
  sections?: DerivedSection[] | null;
  /** Subset of divisional charts for the "vargas" section. Omit for the full Shodasavarga. */
  vargas?: VargaChart[] | null;
  /** Rahu/Ketu aspect convention. Default "seventh_only". */
  node_aspects?: NodeAspects;
  /** Whether Mangal Dosha detection includes the 2nd house. Default true. */
  mangal_include_second?: boolean;
  /** Whether the nodes participate in Moon-based yogas. Default false. */
  include_nodes_in_moon_yogas?: boolean;
  /** Nested dasha depth (0..3). Default 2. */
  dasha_levels?: DashaLevels;
}

/** The POST /api/v1/charts request body. `options` is optional. */
export interface ChartRequest {
  birth: BirthDataInput;
  options?: ChartOptionsInput | null;
}
