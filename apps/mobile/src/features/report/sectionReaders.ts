/**
 * Defensive readers over the SEVEN derived section interiors of a *validated*
 * Astrova report (vargas, aspects, dignities, ashtakavarga, shadbala, yogas,
 * gochara). Companion to ./readers (which reads the chart core) — same posture:
 *
 *   - The report envelope has passed `validateReport`, but section interiors are
 *     intentionally loose (`Json`); the engine owns those shapes. So every reader
 *     here parses defensively and quietly omits anything it doesn't recognize.
 *   - It NEVER computes or invents an astrological value. It only surfaces what
 *     the engine already produced. A section that is absent or the engine marked
 *     `{available:false}` yields an empty/`null` result — the UI then shows the
 *     honest status instead of fabricating content.
 *   - Where the engine already resolved a summary (yogas.summary.*,
 *     shadbala.ranking) these readers prefer it over re-deriving from raw dicts.
 *
 * Engine key names mirror services/ephemeris/.../service.py exactly; see the
 * "astrova-report-json-shapes" reference for the full map.
 */
import type { AstrovaReport } from '@/contract';

// --- shared defensive helpers (mirrors ./readers) -------------------------- //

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
function pickBool(obj: Record<string, unknown> | null, key: string): boolean | undefined {
  if (!obj) return undefined;
  return typeof obj[key] === 'boolean' ? (obj[key] as boolean) : undefined;
}

/** Title-case a lowercase engine body id for display (e.g. `mars` → `Mars`). */
export function titleCaseBody(id: string): string {
  return id.length ? id[0].toUpperCase() + id.slice(1) : id;
}

/** The `sections` record, or null. */
function sectionsOf(report: AstrovaReport): Record<string, unknown> | null {
  return asRecord((report as { sections?: unknown }).sections);
}

/** One section's payload, but only if it's a usable object that isn't an
 * `{available:false}` degrade marker. Returns null for absent/unavailable. */
function usableSection(report: AstrovaReport, key: string): Record<string, unknown> | null {
  const sec = asRecord(sectionsOf(report)?.[key]);
  if (!sec) return null;
  if (sec.available === false) return null;
  return sec;
}

/** Canonical grahas order for stable display (Sun..Saturn, then nodes). */
const GRAHA_ORDER = [
  'sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu', 'ketu',
];
function grahaRank(id: string): number {
  const i = GRAHA_ORDER.indexOf(id.toLowerCase());
  return i === -1 ? GRAHA_ORDER.length : i;
}

// --- dignities ------------------------------------------------------------- //

export interface DignityRow {
  /** Lowercase graha id. */
  planet: string;
  /** Title-cased display name. */
  display: string;
  signNumber?: number;
  signName?: string;
  degreeInSign?: number;
  /** exalted | debilitated | moolatrikona | own_sign | friendly_sign | neutral_sign | inimical_sign */
  dignity?: string;
  /**
   * Combustion (asta): true if the graha is "burnt" by proximity to the Sun.
   * Undefined when the engine reported no combustion state for this body (e.g.
   * the Sun itself, or a chart lacking the Sun) — never fabricated.
   */
  combust?: boolean;
  /** Longitudinal separation from the Sun (degrees), when combustion was computed. */
  combustSeparation?: number;
  /** Combustion orb applied (degrees) — reflects the Mercury/Venus retrograde tightening. */
  combustOrb?: number;
}

export interface DignitiesData {
  rows: DignityRow[];
  /** Bodies the engine deliberately excluded (Rahu/Ketu) + why. */
  excludedBodies: string[];
  excludedReason?: string;
  /** True if the engine supplied a combustion block with per-graha states. */
  hasCombustion: boolean;
}

/**
 * Classical dignities for the seven grahas (Rahu/Ketu deliberately excluded by
 * the engine). Reads `sections.dignities.dignities` (a map keyed by graha).
 */
export function getDignities(report: AstrovaReport): DignitiesData | null {
  const sec = usableSection(report, 'dignities');
  if (!sec) return null;
  const map = asRecord(sec.dignities);
  // Combustion rides inside the dignities payload (sections.dignities.combustion).
  // It may be a states block, or {available:false,...} — read defensively.
  const combustionStates = asRecord(asRecord(sec.combustion)?.states);
  const rows: DignityRow[] = [];
  if (map) {
    for (const [key, value] of Object.entries(map)) {
      const v = asRecord(value);
      if (!v) continue;
      const row: DignityRow = {
        planet: key.toLowerCase(),
        display: titleCaseBody(pickStr(v, ['planet']) ?? key),
        // dignities payload carries a flat `sign` (1-based int), not `sign.number`
        signNumber: pickNum(v, ['sign']),
        signName: pickStr(v, ['sign_name']),
        degreeInSign: pickNum(v, ['degree_in_sign']),
        dignity: pickStr(v, ['dignity']),
      };
      const cs = asRecord(combustionStates?.[key.toLowerCase()]);
      if (cs) {
        const combust = pickBool(cs, 'combust');
        if (combust !== undefined) row.combust = combust;
        row.combustSeparation = pickNum(cs, ['separation']);
        row.combustOrb = pickNum(cs, ['orb']);
      }
      rows.push(row);
    }
  }
  rows.sort((a, b) => grahaRank(a.planet) - grahaRank(b.planet));
  const excluded = asRecord(sec.excluded);
  const excludedBodies = asArray(excluded?.bodies)
    .filter((b): b is string => typeof b === 'string')
    .map((b) => b.toLowerCase());
  if (rows.length === 0 && excludedBodies.length === 0) return null;
  return {
    rows,
    excludedBodies,
    excludedReason: pickStr(excluded, ['reason']),
    hasCombustion: combustionStates !== null,
  };
}

// --- aspects (graha drishti) ----------------------------------------------- //

export interface AspectEdge {
  /** Lowercase graha id casting the aspect. */
  from: string;
  /** Lowercase target id (a graha or "ascendant"). */
  to: string;
  /** The nth aspect (e.g. 7 = 7th/opposition, 5/9 Jupiter, 3/10 Saturn, 4/8 Mars). */
  nth?: number;
  /** True for a classical special aspect (Mars 4/8, Jupiter 5/9, Saturn 3/10). */
  special: boolean;
}

/** Directed aspect edges, in a stable order (by source graha, then target). */
export function getAspects(report: AstrovaReport): AspectEdge[] {
  const sec = usableSection(report, 'aspects');
  if (!sec) return [];
  const edges: AspectEdge[] = [];
  for (const entry of asArray(sec.aspects)) {
    const e = asRecord(entry);
    const from = pickStr(e, ['from']);
    const to = pickStr(e, ['to']);
    if (!from || !to) continue;
    edges.push({
      from: from.toLowerCase(),
      to: to.toLowerCase(),
      nth: pickNum(e, ['nth']),
      special: pickBool(e, 'special') === true,
    });
  }
  edges.sort(
    (a, b) => grahaRank(a.from) - grahaRank(b.from) || grahaRank(a.to) - grahaRank(b.to),
  );
  return edges;
}

// --- ashtakavarga ---------------------------------------------------------- //

export interface BhinnaRow {
  planet: string;
  display: string;
  /** 12 bindu counts, index 0 = Aries .. 11 = Pisces. */
  bindus: number[];
  total?: number;
}

export interface AshtakavargaData {
  /** Sarvashtakavarga: 12 sign totals (index 0 = Aries), sum ~337. */
  sarvaBindus: number[];
  sarvaTotal?: number;
  /** Per-graha Bhinnashtakavarga rows. */
  bhinna: BhinnaRow[];
}

function readBindus(node: Record<string, unknown> | null): number[] {
  return asArray(node?.bindus)
    .map((x) => (typeof x === 'number' && Number.isFinite(x) ? x : null))
    .filter((x): x is number => x !== null);
}

/** Ashtakavarga tallies (SAV + per-planet BAV). Reads `sections.ashtakavarga`. */
export function getAshtakavarga(report: AstrovaReport): AshtakavargaData | null {
  const sec = usableSection(report, 'ashtakavarga');
  if (!sec) return null;
  const sarva = asRecord(sec.sarva);
  const sarvaBindus = readBindus(sarva);
  const bhinnaMap = asRecord(sec.bhinna);
  const bhinna: BhinnaRow[] = [];
  if (bhinnaMap) {
    for (const [key, value] of Object.entries(bhinnaMap)) {
      const v = asRecord(value);
      const bindus = readBindus(v);
      bhinna.push({
        planet: key.toLowerCase(),
        display: titleCaseBody(key),
        bindus,
        total: pickNum(v, ['total']),
      });
    }
  }
  bhinna.sort((a, b) => grahaRank(a.planet) - grahaRank(b.planet));
  if (sarvaBindus.length === 0 && bhinna.length === 0) return null;
  return { sarvaBindus, sarvaTotal: pickNum(sarva, ['total']), bhinna };
}

// --- shadbala -------------------------------------------------------------- //

export interface ShadbalaRow {
  planet: string;
  display: string;
  totalRupas?: number;
  totalVirupas?: number;
}

export interface ShadbalaData {
  /** Strongest-first ranking (as the engine ordered it). */
  ranking: ShadbalaRow[];
  /** True only when every present graha's total is engine-complete (today: false — drik-bala pending). */
  complete: boolean;
  /** Classical grahas absent from the chart. */
  missing: string[];
}

/** Six-fold strength ranking. Reads `sections.shadbala.ranking` (+ completeness). */
export function getShadbala(report: AstrovaReport): ShadbalaData | null {
  const sec = usableSection(report, 'shadbala');
  if (!sec) return null;
  const ranking: ShadbalaRow[] = [];
  for (const entry of asArray(sec.ranking)) {
    const r = asRecord(entry);
    const planet = pickStr(r, ['planet']);
    if (!planet) continue;
    ranking.push({
      planet: planet.toLowerCase(),
      display: titleCaseBody(planet),
      totalRupas: pickNum(r, ['total_rupas']),
      totalVirupas: pickNum(r, ['total_virupas']),
    });
  }
  // Honest completeness: true only if every graha's total.complete is true.
  const grahas = asArray(sec.grahas);
  let complete = grahas.length > 0;
  for (const entry of grahas) {
    const total = asRecord(asRecord(entry)?.total);
    if (pickBool(total, 'complete') !== true) {
      complete = false;
      break;
    }
  }
  const missing = asArray(sec.missing)
    .filter((m): m is string => typeof m === 'string')
    .map((m) => m.toLowerCase());
  if (ranking.length === 0 && missing.length === 0) return null;
  return { ranking, complete, missing };
}

// --- yogas & doshas -------------------------------------------------------- //

export interface DeferredYoga {
  name: string;
  reason?: string;
}

export interface YogasData {
  /** Resolved yoga names present (from the engine's own summary). */
  yogasPresent: string[];
  /** Resolved dosha names present. */
  doshasPresent: string[];
  /** Deliberately-not-computed yogas + why (never faked). */
  deferred: DeferredYoga[];
  /** Classical grahas absent from the chart. */
  missing: string[];
}

/** Detected yogas/doshas. Prefers the engine-resolved `summary` name lists. */
export function getYogas(report: AstrovaReport): YogasData | null {
  const sec = usableSection(report, 'yogas');
  if (!sec) return null;
  const summary = asRecord(sec.summary);
  const yogasPresent = asArray(summary?.yogas_present).filter(
    (x): x is string => typeof x === 'string',
  );
  const doshasPresent = asArray(summary?.doshas_present).filter(
    (x): x is string => typeof x === 'string',
  );
  const deferred: DeferredYoga[] = [];
  for (const entry of asArray(sec.deferred)) {
    const d = asRecord(entry);
    const name = pickStr(d, ['name']);
    if (!name) continue;
    deferred.push({ name, reason: pickStr(d, ['reason']) });
  }
  const missing = asArray(sec.missing)
    .filter((m): m is string => typeof m === 'string')
    .map((m) => m.toLowerCase());
  // A yogas section always carries a summary once it runs; guard anyway.
  if (!summary && deferred.length === 0) return null;
  return { yogasPresent, doshasPresent, deferred, missing };
}

// --- gochara (transits) ---------------------------------------------------- //

export interface TransitRow {
  planet: string;
  display: string;
  /** House from the reference point (Moon or Lagna), 1..12. */
  house?: number;
  /** Sign the planet currently transits, 1..12. */
  transitSign?: number;
  favorable?: boolean;
}

export interface GocharaData {
  /** "moon" or "ascendant" — the point transits are counted from. */
  referenceKind?: string;
  transits: TransitRow[];
}

/** Current transits over the natal chart. Reads `sections.gochara`. */
export function getGochara(report: AstrovaReport): GocharaData | null {
  const sec = usableSection(report, 'gochara');
  if (!sec) return null;
  const transits: TransitRow[] = [];
  for (const entry of asArray(sec.transits)) {
    const t = asRecord(entry);
    const planet = pickStr(t, ['planet']);
    if (!planet) continue;
    transits.push({
      planet: planet.toLowerCase(),
      display: titleCaseBody(planet),
      house: pickNum(t, ['house_from_reference']),
      transitSign: pickNum(t, ['transit_sign']),
      favorable: pickBool(t, 'favorable'),
    });
  }
  if (transits.length === 0) return null;
  const reference = asRecord(sec.reference);
  return { referenceKind: pickStr(reference, ['kind']), transits };
}

// --- vargas (divisional charts) -------------------------------------------- //

export interface VargaBody {
  /** "ascendant" or a lowercase graha id. */
  body: string;
  display: string;
  signNumber?: number;
  signName?: string;
}

export interface VargaChart {
  /** Divisional key, e.g. "D1", "D9", "D10". */
  key: string;
  bodies: VargaBody[];
}

/** D1/D9/D10 first (spec priority), then the remaining classical vargas. */
const PREFERRED_VARGA_ORDER = [
  'D1', 'D9', 'D10', 'D2', 'D3', 'D4', 'D7', 'D12',
  'D16', 'D20', 'D24', 'D27', 'D30', 'D40', 'D45', 'D60',
];
function vargaRank(key: string): number {
  const i = PREFERRED_VARGA_ORDER.indexOf(key.toUpperCase());
  return i === -1 ? PREFERRED_VARGA_ORDER.length : i;
}

/** Body order within a varga: Ascendant first, then Sun..Ketu. */
function bodyRank(id: string): number {
  if (id.toLowerCase() === 'ascendant') return -1;
  return grahaRank(id);
}

/**
 * Divisional charts. Returns each present varga as an ordered body→sign list,
 * D1/D9/D10 first. Pass `only` to limit to specific keys (e.g. the three that
 * the report surfaces prominently).
 */
export function getVargas(report: AstrovaReport, only?: string[]): VargaChart[] {
  const sec = usableSection(report, 'vargas');
  if (!sec) return [];
  const charts = asRecord(sec.charts);
  if (!charts) return [];
  const wanted = only?.map((k) => k.toUpperCase());
  const out: VargaChart[] = [];
  for (const [key, value] of Object.entries(charts)) {
    if (wanted && !wanted.includes(key.toUpperCase())) continue;
    const bodyMap = asRecord(value);
    if (!bodyMap) continue;
    const bodies: VargaBody[] = [];
    for (const [body, signInfo] of Object.entries(bodyMap)) {
      const s = asRecord(signInfo);
      bodies.push({
        body: body.toLowerCase(),
        display: body.toLowerCase() === 'ascendant' ? 'Lagna' : titleCaseBody(body),
        signNumber: pickNum(s, ['number']),
        signName: pickStr(s, ['name']),
      });
    }
    bodies.sort((a, b) => bodyRank(a.body) - bodyRank(b.body));
    if (bodies.length > 0) out.push({ key: key.toUpperCase(), bodies });
  }
  out.sort((a, b) => vargaRank(a.key) - vargaRank(b.key));
  return out;
}
