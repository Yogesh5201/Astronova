/**
 * ChartFacts — a single, reusable interpretation context built once from a
 * validated report and shared by every life-area analyzer.
 *
 * It surfaces exactly what the deterministic engine produced, pre-organized the
 * way classical analysis needs it: the ascendant, planets keyed by id, the
 * twelve houses each resolved to its sign, its lord (via the classical rulership
 * table) and the planets tenanting it, the dignities section, the Vimśottarī
 * daśā timeline, and the gochara section when present. It computes NO astronomy
 * of its own — house lords are a fixed rulership lookup, not a calculation — and
 * omits anything the engine didn't supply rather than inventing it.
 */
import type { AstrovaReport } from '@/contract';
import {
  getAscendant,
  getHouses,
  getPlanets,
  type AngleInfo,
  type PlanetRow,
} from '@/features/report/readers';
import { asArray, asRecord, pickNum, pickStr } from './json';
import { readMahadashas, type DashaPeriod } from './dashas';
import { SIGN_LORD, type Graha } from './vedic';

/** One house resolved for interpretation: sign, lord, and its occupants. */
export interface HouseFact {
  house: number;
  signNumber?: number;
  /** Classical ruler of the house's sign, or undefined if the sign is unknown. */
  lord?: Graha;
  /** Planets the engine placed in this house (may be empty). */
  occupants: PlanetRow[];
}

/** A single planet's transit, counted from the gochara reference point. */
export interface TransitInfo {
  house?: number;
  favorable?: boolean;
}

/** The gochara (transit) section, if the report carried one. */
export interface Gochara {
  /** "ascendant" or "moon" — the point transits are counted from. */
  referenceKind?: string;
  /** Lowercased graha id → its transit. */
  transits: Map<string, TransitInfo>;
}

export interface ChartFacts {
  /** The source report, kept for the rare analyzer that needs a deeper read. */
  report: AstrovaReport;
  ascendant: AngleInfo;
  ascendantSignNumber?: number;
  planets: PlanetRow[];
  /** Planets keyed by lowercased `bodyId ?? name`. */
  byId: Map<string, PlanetRow>;
  /** Houses 1–12 keyed by number (only those the engine supplied). */
  houses: Map<number, HouseFact>;
  /** Lowercased graha id → dignity string (7 classical grahas). */
  dignities: Map<string, string>;
  /** Full nested Vimśottarī mahādaśā list, or [] if absent. */
  mahadashas: DashaPeriod[];
  /** Gochara transits, or null if the report didn't include the section. */
  gochara: Gochara | null;
  /** The Moon's sign number, when known (used by several areas). */
  moonSignNumber?: number;
  /** False only when the chart has neither houses nor planets. */
  hasChart: boolean;
}

/** bodyId → dignity string, from sections.dignities.dignities (7 classical grahas). */
function readDignities(report: AstrovaReport): Map<string, string> {
  const out = new Map<string, string>();
  const section = asRecord(report.sections?.dignities as unknown);
  const map = asRecord(section?.dignities);
  if (!map) return out;
  for (const [key, value] of Object.entries(map)) {
    const dignity = pickStr(asRecord(value), ['dignity']);
    if (dignity) out.set(key.toLowerCase(), dignity);
  }
  return out;
}

/** sections.gochara → transit house-from-reference per planet, or null if absent. */
function readGochara(report: AstrovaReport): Gochara | null {
  const section = asRecord(report.sections?.gochara as unknown);
  if (!section) return null;
  const list = asArray(section.transits);
  if (list.length === 0) return null;
  const transits = new Map<string, TransitInfo>();
  for (const entry of list) {
    const t = asRecord(entry);
    const planet = pickStr(t, ['planet']);
    if (!planet) continue;
    transits.set(planet.toLowerCase(), {
      house: pickNum(t, ['house_from_reference']),
      favorable: typeof t?.favorable === 'boolean' ? (t.favorable as boolean) : undefined,
    });
  }
  const reference = asRecord(section.reference);
  return { referenceKind: pickStr(reference, ['kind']), transits };
}

/**
 * Build the shared interpretation context from a validated report. Pure and
 * deterministic: given the same report it always yields the same facts.
 */
export function buildChartFacts(report: AstrovaReport): ChartFacts {
  const ascendant = getAscendant(report);
  const planets = getPlanets(report);
  const houseRows = getHouses(report);

  const byId = new Map<string, PlanetRow>();
  for (const p of planets) byId.set((p.bodyId ?? p.name).toLowerCase(), p);

  const houses = new Map<number, HouseFact>();
  for (const h of houseRows) {
    houses.set(h.house, {
      house: h.house,
      signNumber: h.signNumber,
      lord: h.signNumber ? SIGN_LORD[h.signNumber] : undefined,
      occupants: planets.filter((p) => p.house === h.house),
    });
  }

  const moon = byId.get('moon');

  return {
    report,
    ascendant,
    ascendantSignNumber: ascendant.sign.number,
    planets,
    byId,
    houses,
    dignities: readDignities(report),
    mahadashas: readMahadashas(report),
    gochara: readGochara(report),
    moonSignNumber: moon?.sign.number,
    hasChart: houseRows.length > 0 || planets.length > 0,
  };
}

/** Convenience: the {@link HouseFact} for a house number, if the engine had it. */
export function houseFact(facts: ChartFacts, house: number): HouseFact | undefined {
  return facts.houses.get(house);
}

/** Convenience: a planet row by graha id (lowercased), if present. */
export function planet(facts: ChartFacts, graha: string): PlanetRow | undefined {
  return facts.byId.get(graha.toLowerCase());
}
