/**
 * Vimśottarī daśā reader for timing.
 *
 * The engine emits `chart.dashas.mahadashas[]`, each period being
 * `{ lord, level, start_iso, end_iso, duration_years, sub_periods[] }` with
 * antardaśās nested under `sub_periods` (default depth 2). Crucially the engine
 * exposes NO "current period" pointer — so, to answer *when*, we compute the
 * running mahādaśā and antardaśā ourselves by comparing the ISO instants to a
 * supplied `now`. We never invent dates; we only locate and format the windows
 * the engine already produced.
 *
 * Self-contained copy for the analysis feature (mirrors the reader the legacy
 * `reading/` feature used) so the framework has no cross-feature dependency.
 */
import type { AstrovaReport } from '@/contract';
import { asArray, asRecord, num, pickStr } from './json';
import type { Graha } from './vedic';

export interface DashaPeriod {
  lord?: string;
  level?: number;
  start?: Date;
  end?: Date;
  startIso?: string;
  endIso?: string;
  subPeriods: DashaPeriod[];
}

export interface ActiveDasha {
  maha?: DashaPeriod;
  antar?: DashaPeriod;
}

function parseIso(value: string | undefined): Date | undefined {
  if (!value) return undefined;
  const t = Date.parse(value);
  return Number.isFinite(t) ? new Date(t) : undefined;
}

function readPeriod(entry: unknown): DashaPeriod | null {
  const d = asRecord(entry);
  if (!d) return null;
  const startIso = pickStr(d, ['start_iso', 'start', 'start_date', 'from']);
  const endIso = pickStr(d, ['end_iso', 'end', 'end_date', 'to']);
  return {
    lord: pickStr(d, ['lord', 'planet', 'body', 'graha', 'name']),
    level: num(d.level),
    start: parseIso(startIso),
    end: parseIso(endIso),
    startIso,
    endIso,
    subPeriods: asArray(d.sub_periods)
      .map(readPeriod)
      .filter((p): p is DashaPeriod => p !== null),
  };
}

/** The full mahādaśā list (nested), or [] when the engine included none. */
export function readMahadashas(report: AstrovaReport): DashaPeriod[] {
  const dashas = asRecord(asRecord(report.chart)?.dashas);
  if (!dashas) return [];
  const list =
    asArray(dashas.mahadashas).length > 0
      ? asArray(dashas.mahadashas)
      : asArray(dashas.maha_dashas).length > 0
        ? asArray(dashas.maha_dashas)
        : asArray(dashas.periods);
  return list.map(readPeriod).filter((p): p is DashaPeriod => p !== null);
}

/** True when `now` falls within [start, end) of a period (missing bounds are permissive). */
function contains(period: DashaPeriod, now: Date): boolean {
  const t = now.getTime();
  if (period.start && t < period.start.getTime()) return false;
  if (period.end && t >= period.end.getTime()) return false;
  return Boolean(period.start || period.end);
}

/**
 * Locate the running mahādaśā and, within it, the running antardaśā by comparing
 * to `now`. Returns empty when nothing parseable brackets the moment.
 */
export function findActiveDasha(periods: DashaPeriod[], now: Date): ActiveDasha {
  const maha = periods.find((p) => contains(p, now));
  if (!maha) return {};
  const antar = maha.subPeriods.find((p) => contains(p, now));
  return { maha, antar };
}

/**
 * Future mahādaśās whose lord is one of `lords`, in chronological order — the
 * classical "when" windows for whatever those lords signify. Only periods that
 * *begin after* `now` count as upcoming, so the currently-running period (shown
 * separately) is never duplicated here.
 */
export function upcomingPeriodsForLords(
  periods: DashaPeriod[],
  lords: ReadonlySet<Graha | string>,
  now: Date,
  limit = 3,
): DashaPeriod[] {
  const out: DashaPeriod[] = [];
  for (const p of periods) {
    if (!p.lord || !lords.has(p.lord)) continue;
    if (p.start && p.start.getTime() <= now.getTime()) continue; // past or currently active
    out.push(p);
    if (out.length >= limit) break;
  }
  return out;
}
