/**
 * Shared Vimśottarī daśā timing composition — the reusable "when" block for
 * every life area, generalized from the proven career reading.
 *
 * Given the set of grahas that classically activate an area (its house lords,
 * house occupants, and natural kārakas) and a describer of each graha's role,
 * it names the running mahā/antardaśā and the upcoming windows those grahas
 * rule. It never invents dates: it only locates and formats the periods the
 * engine already produced, and says plainly when no timeline is present.
 */
import type { ChartFacts } from './facts';
import { findActiveDasha, upcomingPeriodsForLords, type DashaPeriod } from './dashas';
import { GRAHA_BARE } from './vedic';

export interface AreaTiming {
  intro?: string;
  /** Current + upcoming window sentences (may be empty). */
  lines: string[];
  /** Set when the report carried no daśā timeline. */
  missing?: string;
}

const MONTHS = [
  'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
  'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec',
];

/** "Mar 2027" — month precision only; daśā windows span years, not days. */
function monthYear(d: Date | undefined): string | undefined {
  if (!d) return undefined;
  return `${MONTHS[d.getUTCMonth()]} ${d.getUTCFullYear()}`;
}

function windowLabel(p: DashaPeriod): string | undefined {
  const from = monthYear(p.start);
  const to = monthYear(p.end);
  if (from && to) return `${from} – ${to}`;
  if (to) return `until ${to}`;
  if (from) return `from ${from}`;
  return undefined;
}

/** Bare graha display name, falling back to the raw lord id. */
function lordName(lord: string): string {
  return GRAHA_BARE[lord] ?? lord;
}

/** The lords of the currently-running mahā and antardaśā (by id), if any. */
export function findActiveLord(facts: ChartFacts, now: Date): { maha?: string; antar?: string } {
  const { maha, antar } = findActiveDasha(facts.mahadashas, now);
  return { maha: maha?.lord, antar: antar?.lord };
}

/**
 * Build the daśā timing block for an area.
 *
 * @param lords   grahas that activate the area (lowercased ids)
 * @param roleOf  describes why a given lord matters to the area, e.g.
 *                "as lord of your 7th house"
 * @param subject short phrase for the area's "when", e.g. "marriage"
 */
export function buildAreaTiming(
  facts: ChartFacts,
  now: Date,
  lords: ReadonlySet<string>,
  roleOf: (lord: string) => string,
  subject: string,
): AreaTiming {
  const mahadashas = facts.mahadashas;
  if (mahadashas.length === 0) {
    return {
      lines: [],
      missing:
        'This report doesn’t include a Vimśottarī daśā timeline, so period-based timing can’t be shown.',
    };
  }

  const lines: string[] = [];
  const intro =
    `Classically the timing of ${subject} is read from the daśā periods that activate its ` +
    'significators — the relevant house lords, any planets placed in those houses, and the natural kārakas.';

  const { maha, antar } = findActiveDasha(mahadashas, now);
  if (maha?.lord) {
    const mahaUntil = monthYear(maha.end);
    const antarPart = antar?.lord
      ? `, within the ${lordName(antar.lord)} antardaśā${
          monthYear(antar.end) ? ` (until ${monthYear(antar.end)})` : ''
        }`
      : '';
    const activates =
      lords.has(maha.lord) || (antar?.lord ? lords.has(antar.lord) : false);
    lines.push(
      `You are currently in the ${lordName(maha.lord)} mahādaśā` +
        `${mahaUntil ? ` (until ${mahaUntil})` : ''}${antarPart}. ` +
        (activates
          ? `This period directly touches these significators — classically an active window for ${subject}.`
          : `This is not primarily a window for ${subject}; the activating periods are noted below.`),
    );
  }

  const upcoming = upcomingPeriodsForLords(mahadashas, lords, now, 3);
  for (const p of upcoming) {
    if (!p.lord) continue;
    const label = windowLabel(p);
    lines.push(
      `The ${lordName(p.lord)} mahādaśā${label ? ` (${label})` : ''} — ${roleOf(p.lord)} — ` +
        `is a classically significant window for ${subject}.`,
    );
  }
  if (upcoming.length === 0) {
    lines.push(
      'None of the activating daśās begin (or remain) ahead in the computed timeline; the current ' +
        'period above is the operative one.',
    );
  }

  return { intro, lines };
}
