/**
 * Offline place search — turns a typed query into ranked {@link Place} matches,
 * with zero network access. This is what lets the app derive latitude,
 * longitude, and IANA timezone from a place name so people never have to type
 * coordinates by hand.
 *
 * The dataset (`@/data/places`) is small (~300 curated cities), so a linear
 * scan per keystroke is more than fast enough and needs no index structure.
 * Matching is diacritics-insensitive and case-insensitive; ranking favors
 * (in order) exact name hits, name prefixes, alias hits, substring hits, and
 * finally region/country context, breaking ties by population so the most
 * likely city surfaces first.
 */
import { PLACES, type Place } from '@/data/places';

/** Fold diacritics + lowercase + collapse whitespace. Mirrors the generator. */
export function foldText(input: string): string {
  return input
    .normalize('NFKD')
    // strip combining diacritical marks (U+0300–U+036F)
    .replace(/[̀-ͯ]/g, '')
    .toLowerCase()
    .replace(/\s+/g, ' ')
    .trim();
}

/** A place plus its match score, highest first. */
export interface PlaceMatch {
  place: Place;
  score: number;
}

// Precomputed, folded search fields for every place — built once at module load.
interface Indexed {
  place: Place;
  name: string; // folded display name
  admin: string; // folded region
  country: string; // folded country
  haystack: string; // folded "name admin country + aliases" for token matching
}

const INDEX: readonly Indexed[] = PLACES.map((place) => {
  const name = foldText(place.name);
  const admin = foldText(place.admin);
  const country = foldText(place.country);
  const haystack = [name, admin, country, ...place.aliases].filter(Boolean).join(' ');
  return { place, name, admin, country, haystack };
});

// Score tiers — larger is a better match.
const S_NAME_EXACT = 100;
const S_ALIAS_EXACT = 92;
const S_NAME_PREFIX = 80;
const S_ALIAS_PREFIX = 70;
const S_NAME_SUBSTR = 56;
const S_ALIAS_SUBSTR = 48;
const S_REGION_PREFIX = 34; // admin/country starts with query
const S_TOKENS_ALL = 30; // every query token appears somewhere (multi-word fallback)

/** Score one indexed place against an already-folded query. 0 = no match. */
function scoreOne(ix: Indexed, q: string, tokens: readonly string[]): number {
  if (ix.name === q) return S_NAME_EXACT + popBoost(ix.place);
  for (const a of ix.place.aliases) {
    if (a === q) return S_ALIAS_EXACT + popBoost(ix.place);
  }

  let best = 0;
  if (ix.name.startsWith(q)) best = Math.max(best, S_NAME_PREFIX);
  for (const a of ix.place.aliases) {
    if (a.startsWith(q)) {
      best = Math.max(best, S_ALIAS_PREFIX);
      break;
    }
  }
  if (best === 0 && ix.name.includes(q)) best = Math.max(best, S_NAME_SUBSTR);
  if (best === 0) {
    for (const a of ix.place.aliases) {
      if (a.includes(q)) {
        best = Math.max(best, S_ALIAS_SUBSTR);
        break;
      }
    }
  }
  if (best === 0 && (ix.admin.startsWith(q) || ix.country.startsWith(q))) {
    best = Math.max(best, S_REGION_PREFIX);
  }
  // Multi-word fallback: "mumbai india", "new york us" — every token present.
  if (best === 0 && tokens.length > 1 && tokens.every((t) => ix.haystack.includes(t))) {
    best = S_TOKENS_ALL;
  }

  return best > 0 ? best + popBoost(ix.place) : 0;
}

/**
 * A tiny population tiebreaker in [0, ~1). Keeps tiers intact (a prefix never
 * outranks an exact match) while surfacing the bigger city within a tier.
 */
function popBoost(p: Place): number {
  // log-scaled so a 20,000k metro and a 500k town differ by <1 point.
  return Math.min(0.99, Math.log10(1 + p.pop) / 10);
}

/**
 * Search the offline dataset. An empty query returns the most populous places
 * (India first, matching the dataset order) so the list is useful before the
 * user types. Results are sorted by score, then population, then name.
 */
export function searchPlaces(query: string, limit = 8): Place[] {
  const q = foldText(query);
  if (q.length === 0) {
    return PLACES.slice(0, limit);
  }
  const tokens = q.split(' ').filter(Boolean);

  const matched: PlaceMatch[] = [];
  for (const ix of INDEX) {
    const score = scoreOne(ix, q, tokens);
    if (score > 0) matched.push({ place: ix.place, score });
  }

  matched.sort((a, b) => {
    if (b.score !== a.score) return b.score - a.score;
    if (b.place.pop !== a.place.pop) return b.place.pop - a.place.pop;
    return a.place.name.localeCompare(b.place.name);
  });

  return matched.slice(0, limit).map((m) => m.place);
}

/** Human-readable "City, Region, Country" label (skips empty region). */
export function formatPlaceLabel(p: Place): string {
  return [p.name, p.admin, p.country].filter(Boolean).join(', ');
}

/** Short "Region · Country" secondary line for result rows (region optional). */
export function formatPlaceContext(p: Place): string {
  return [p.admin, p.country].filter(Boolean).join(', ');
}
