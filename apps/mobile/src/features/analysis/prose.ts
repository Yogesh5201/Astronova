/**
 * Shared grounded-prose helpers for the analysis framework.
 *
 * These turn engine values into plain, honest sentences. Every helper emits ONLY
 * what it was given: a placement phrase names a house only when a house number
 * exists (never a fabricated "0th house"), a dignity clause appears only when the
 * engine supplied a dignity, and so on. They contain no astronomy and no
 * prediction — only the fixed classical vocabulary from `./vedic`.
 */
import type { PlanetRow } from '@/features/report/readers';
import {
  DIGNITY_GLOSS,
  HOUSE_MEANING,
  SIGN_NAME,
  houseOrdinal,
} from './vedic';

/** Join names into "a", "a and b", or "a, b and c". */
export function joinList(names: string[]): string {
  if (names.length === 0) return '';
  if (names.length === 1) return names[0];
  return `${names.slice(0, -1).join(', ')} and ${names[names.length - 1]}`;
}

/** Sign name for a planet row, preferring the engine's own name. */
export function planetSign(p: PlanetRow): string | undefined {
  return p.sign.name ?? (p.sign.number ? SIGN_NAME[p.sign.number] : undefined);
}

/** " — the house of …" clause for a house, or '' when the house has no gloss. */
export function houseMeaningClause(house: number | undefined): string {
  if (house === undefined) return '';
  const meaning = HOUSE_MEANING[house];
  return meaning ? ` — the house of ${meaning}` : '';
}

/**
 * A grounded placement phrase like "in the 6th house — the house of …, in
 * Cancer". Emits ONLY what the engine gave: the house clause appears only when a
 * house number exists, the sign clause only when a sign exists. Returns '' when
 * neither is known.
 */
export function placement(row: PlanetRow): string {
  const parts: string[] = [];
  if (row.house !== undefined) {
    parts.push(`in the ${houseOrdinal(row.house)} house${houseMeaningClause(row.house)}`);
  }
  const sign = planetSign(row);
  if (sign) parts.push(`in ${sign}`);
  return parts.join(', ');
}

/** " (exalted — very strong)" style clause for a graha's dignity, or ''. */
export function dignityClause(
  bodyId: string | undefined,
  dignities: Map<string, string>,
): string {
  if (!bodyId) return '';
  const d = dignities.get(bodyId.toLowerCase());
  const gloss = d ? DIGNITY_GLOSS[d] : undefined;
  return gloss ? ` (${gloss})` : '';
}

/** The standing caveat shared by every reading: interpretation, not prediction. */
export const CAVEAT =
  'This reading applies classical Jyotiṣa principles to the positions Astrova computed with the ' +
  'Swiss Ephemeris. It describes tendencies and traditional windows in that framework — not a ' +
  'guarantee of specific events or exact dates. Treat it as classical interpretation, not prediction.';
