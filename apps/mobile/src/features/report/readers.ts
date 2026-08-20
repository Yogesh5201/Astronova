/**
 * Defensive readers + formatters over a *validated* Astrova report.
 *
 * The report envelope has already passed `validateReport` (the API client
 * rejects any 200 body that doesn't — a hard contract failure, never a
 * fabrication). But the chart interior is intentionally loose (`Json`), because
 * the deterministic engine owns those shapes and the app must not redeclare or
 * re-derive them. So every reader here is defensive: it extracts what it
 * recognizes from the engine's serialized `contract.py` shapes and quietly
 * omits anything absent. It NEVER computes or invents astrological values — it
 * only surfaces what the engine already produced.
 *
 * Engine field names mirror services/ephemeris/.../contract.py exactly:
 *   PlanetPosition: body_id, display, sidereal_longitude, speed_longitude,
 *                   retrograde, sign{number,name,sanskrit,lord,degree_in_sign},
 *                   nakshatra{number,name,lord,deity,symbol,pada,degree_in_nakshatra},
 *                   house
 *   Angle (ascendant/midheaven): sidereal_longitude, sign{...}, nakshatra{...}
 *   HouseCusp: house, sidereal_longitude, sign_number
 */
import type { AstrovaReport } from '@/contract';

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

function asArray(value: unknown): unknown[] {
  return Array.isArray(value) ? value : [];
}

function str(value: unknown): string | undefined {
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}

function num(value: unknown): number | undefined {
  return typeof value === 'number' && Number.isFinite(value) ? value : undefined;
}

/** First string found among the given keys of a record. */
function pickStr(obj: Record<string, unknown> | null, keys: string[]): string | undefined {
  if (!obj) return undefined;
  for (const k of keys) {
    const v = str(obj[k]);
    if (v !== undefined) return v;
  }
  return undefined;
}

function pickNum(obj: Record<string, unknown> | null, keys: string[]): number | undefined {
  if (!obj) return undefined;
  for (const k of keys) {
    const v = num(obj[k]);
    if (v !== undefined) return v;
  }
  return undefined;
}

// --- formatters ------------------------------------------------------------ //

const DEGREE = '°';

/** Format a within-sign degree as `12°34'` (degrees + arc-minutes). */
export function formatSignDegree(degreeInSign: number | undefined): string | undefined {
  if (degreeInSign === undefined) return undefined;
  const clamped = ((degreeInSign % 30) + 30) % 30;
  let d = Math.floor(clamped);
  let m = Math.round((clamped - d) * 60);
  if (m === 60) {
    m = 0;
    d += 1;
  }
  return `${d}${DEGREE}${m.toString().padStart(2, '0')}'`;
}

/** Format a signed ecliptic longitude as `123.45°`. */
export function formatLongitude(deg: number | undefined): string | undefined {
  if (deg === undefined) return undefined;
  return `${deg.toFixed(2)}${DEGREE}`;
}

const MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

/** Format a birth-data-like record into a readable date + time line. */
export function formatBirthDateTime(birth: {
  year: number;
  month: number;
  day: number;
  hour: number;
  minute: number;
}): string {
  const mon = MONTHS[Math.min(Math.max(birth.month - 1, 0), 11)];
  const hh = birth.hour.toString().padStart(2, '0');
  const mm = birth.minute.toString().padStart(2, '0');
  return `${birth.day} ${mon} ${birth.year} · ${hh}:${mm}`;
}

/** Format a decimal coordinate with a hemisphere suffix, e.g. `23.26°N`. */
export function formatCoordinate(value: number, positive: string, negative: string): string {
  const hemi = value >= 0 ? positive : negative;
  return `${Math.abs(value).toFixed(2)}${DEGREE}${hemi}`;
}

/** Slice an ISO datetime down to a date (YYYY-MM-DD), or return as-is. */
export function isoToDate(value: string | undefined): string | undefined {
  if (!value) return undefined;
  const m = /^(\d{4}-\d{2}-\d{2})/.exec(value);
  return m ? m[1] : value;
}

// --- normalized structures ------------------------------------------------- //

export interface SignInfo {
  number?: number;
  name?: string;
  sanskrit?: string;
  degreeInSign?: number;
}

export interface NakshatraInfo {
  name?: string;
  pada?: number;
}

export interface AngleInfo {
  longitude?: number;
  sign: SignInfo;
  nakshatra: NakshatraInfo;
}

export interface PlanetRow {
  key: string;
  /** Display name (engine `display`, falling back to a title-cased body_id). */
  name: string;
  bodyId?: string;
  sign: SignInfo;
  nakshatra: NakshatraInfo;
  house?: number;
  longitude?: number;
  retrograde: boolean;
}

export interface HouseRow {
  house: number;
  signNumber?: number;
  longitude?: number;
}

export interface DashaRow {
  key: string;
  lord?: string;
  start?: string;
  end?: string;
}

function readSign(node: Record<string, unknown> | null): SignInfo {
  const sign = asRecord(node?.sign);
  return {
    number: pickNum(sign, ['number']),
    name: pickStr(sign, ['name']),
    sanskrit: pickStr(sign, ['sanskrit']),
    degreeInSign: pickNum(sign, ['degree_in_sign']),
  };
}

function readNakshatra(node: Record<string, unknown> | null): NakshatraInfo {
  const nak = asRecord(node?.nakshatra);
  return {
    name: pickStr(nak, ['name']),
    pada: pickNum(nak, ['pada']),
  };
}

function titleCase(value: string): string {
  return value.length ? value[0].toUpperCase() + value.slice(1) : value;
}

/** Read the ascendant (or another Angle node) into a normalized shape. */
export function readAngle(node: unknown): AngleInfo {
  const obj = asRecord(node);
  return {
    longitude: pickNum(obj, ['sidereal_longitude']),
    sign: readSign(obj),
    nakshatra: readNakshatra(obj),
  };
}

/** The ascendant Angle from the report chart. */
export function getAscendant(report: AstrovaReport): AngleInfo {
  return readAngle(asRecord(report.chart)?.ascendant);
}

/** The midheaven Angle from the report chart. */
export function getMidheaven(report: AstrovaReport): AngleInfo {
  return readAngle(asRecord(report.chart)?.midheaven);
}

/** Normalized planet rows in engine order. */
export function getPlanets(report: AstrovaReport): PlanetRow[] {
  const planets = asArray(asRecord(report.chart)?.planets);
  const rows: PlanetRow[] = [];
  planets.forEach((entry, i) => {
    const p = asRecord(entry);
    if (!p) return;
    const bodyId = pickStr(p, ['body_id']);
    const display = pickStr(p, ['display', 'name']) ?? (bodyId ? titleCase(bodyId) : `Body ${i + 1}`);
    rows.push({
      key: bodyId ?? `${display}-${i}`,
      name: display,
      bodyId,
      sign: readSign(p),
      nakshatra: readNakshatra(p),
      house: pickNum(p, ['house']),
      longitude: pickNum(p, ['sidereal_longitude']),
      retrograde: p.retrograde === true,
    });
  });
  return rows;
}

/** Normalized house cusps in engine order. */
export function getHouses(report: AstrovaReport): HouseRow[] {
  const houses = asArray(asRecord(report.chart)?.houses);
  const rows: HouseRow[] = [];
  houses.forEach((entry) => {
    const h = asRecord(entry);
    const house = pickNum(h, ['house']);
    if (house === undefined) return;
    rows.push({
      house,
      signNumber: pickNum(h, ['sign_number']),
      longitude: pickNum(h, ['sidereal_longitude']),
    });
  });
  return rows;
}

/**
 * The Vimśottarī mahādaśā sequence, if the engine included one. Read very
 * defensively across plausible key names; returns [] when nothing parseable.
 */
export function getDashaSequence(report: AstrovaReport): DashaRow[] {
  const dashas = asRecord(asRecord(report.chart)?.dashas);
  if (!dashas) return [];
  const list =
    asArray(dashas.mahadashas).length > 0
      ? asArray(dashas.mahadashas)
      : asArray(dashas.maha_dashas).length > 0
        ? asArray(dashas.maha_dashas)
        : asArray(dashas.periods);
  const rows: DashaRow[] = [];
  list.forEach((entry, i) => {
    const d = asRecord(entry);
    if (!d) return;
    rows.push({
      key: `${i}`,
      lord: pickStr(d, ['lord', 'planet', 'body', 'graha', 'name']),
      start: isoToDate(pickStr(d, ['start', 'start_date', 'from', 'start_iso'])),
      end: isoToDate(pickStr(d, ['end', 'end_date', 'to', 'end_iso'])),
    });
  });
  return rows;
}

export interface CalculationMeta {
  ayanamshaName?: string;
  ayanamshaValue?: number;
  ephemeris?: string;
  utc?: string;
  local?: string;
  timezone?: string;
  houseSystem?: string;
}

/** Calculation provenance from chart.meta + report.conventions (all optional). */
export function getCalculationMeta(report: AstrovaReport): CalculationMeta {
  const meta = asRecord(asRecord(report.chart)?.meta);
  const conv = asRecord(report.conventions);
  return {
    ayanamshaName: pickStr(meta, ['ayanamsha_name']) ?? pickStr(conv, ['ayanamsha', 'ayanamsha_name']),
    ayanamshaValue: pickNum(meta, ['ayanamsha_value_deg', 'ayanamsha_value']),
    ephemeris: pickStr(meta, ['ephemeris_actually_used', 'ephemeris']),
    utc: pickStr(meta, ['utc_iso', 'utc']),
    local: pickStr(meta, ['local_iso', 'local']),
    timezone: pickStr(meta, ['iana_timezone', 'timezone']),
    houseSystem: pickStr(conv, ['house_system', 'houses']),
  };
}

/** Report highlights (already a string[] by contract; guarded anyway). */
export function getHighlights(report: AstrovaReport): string[] {
  return asArray(report.highlights).filter((h): h is string => typeof h === 'string');
}
