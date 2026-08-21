/**
 * Full Vimśottarī daśā tree reader + active-period detection, for the report
 * presentation layer. Companion to ./readers.
 *
 * The engine emits `chart.dashas.mahadashas[]`, each period
 *   { lord, level (1=maha,2=antar,3=pratyantar), start_iso, end_iso,
 *     duration_years, sub_periods[] }
 * recursively nested (a mahādaśā's `sub_periods` are its antardaśās, whose
 * `sub_periods` are pratyantardaśās). Crucially the engine ships **no
 * current/active pointer** — so `findActivePath` computes the running period at
 * each level purely by comparing `now` to each period's [start, end) window.
 *
 * Pure, defensive, offline, and never-fabricating: unparseable or missing
 * periods are simply skipped, and if nothing contains `now` (e.g. a date past
 * the computed timeline) the active path is empty rather than guessed.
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
function pickStr(obj: Record<string, unknown> | null, keys: string[]): string | undefined {
  if (!obj) return undefined;
  for (const k of keys) {
    const v = str(obj[k]);
    if (v !== undefined) return v;
  }
  return undefined;
}

function titleCase(value: string): string {
  return value.length ? value[0].toUpperCase() + value.slice(1) : value;
}

/** Slice an ISO datetime down to a date (YYYY-MM-DD) for display. */
function toDate(value: string | undefined): string | undefined {
  if (!value) return undefined;
  const m = /^(\d{4}-\d{2}-\d{2})/.exec(value);
  return m ? m[1] : value;
}

export interface DashaNode {
  /** Stable index path key, e.g. "2" (maha) or "2.1" (antar) or "2.1.0". */
  key: string;
  /** Lowercase daśā lord id, or undefined if the engine omitted it. */
  lord?: string;
  /** Title-cased lord for display. */
  display: string;
  /** 1 = mahā, 2 = antar, 3 = pratyantar (as the engine tagged it). */
  level?: number;
  /** Raw ISO start/end (kept for time comparison). */
  startIso?: string;
  endIso?: string;
  /** Display dates (YYYY-MM-DD). */
  start?: string;
  end?: string;
  children: DashaNode[];
}

function readPeriod(entry: unknown, key: string): DashaNode | null {
  const d = asRecord(entry);
  if (!d) return null;
  const lord = pickStr(d, ['lord', 'planet', 'body', 'graha', 'name']);
  const startIso = pickStr(d, ['start_iso', 'start', 'start_date', 'from']);
  const endIso = pickStr(d, ['end_iso', 'end', 'end_date', 'to']);
  const children: DashaNode[] = [];
  asArray(d.sub_periods).forEach((sub, i) => {
    const child = readPeriod(sub, `${key}.${i}`);
    if (child) children.push(child);
  });
  return {
    key,
    lord: lord?.toLowerCase(),
    display: lord ? titleCase(lord) : '—',
    level: num(d.level),
    startIso,
    endIso,
    start: toDate(startIso),
    end: toDate(endIso),
    children,
  };
}

/**
 * The nested mahādaśā tree (maha → antar → pratyantar), in engine order. Returns
 * [] when the report carried no daśā timeline.
 */
export function getDashaTree(report: AstrovaReport): DashaNode[] {
  const dashas = asRecord(asRecord((report as { chart?: unknown }).chart)?.dashas);
  if (!dashas) return [];
  const list =
    asArray(dashas.mahadashas).length > 0
      ? asArray(dashas.mahadashas)
      : asArray(dashas.maha_dashas).length > 0
        ? asArray(dashas.maha_dashas)
        : asArray(dashas.periods);
  const roots: DashaNode[] = [];
  list.forEach((entry, i) => {
    const node = readPeriod(entry, `${i}`);
    if (node) roots.push(node);
  });
  return roots;
}

/** Parse an ISO instant to epoch ms, or null if unusable. */
function instant(iso: string | undefined): number | null {
  if (!iso) return null;
  const ms = Date.parse(iso);
  return Number.isFinite(ms) ? ms : null;
}

/** True when `now` falls in a node's [start, end) window (both parseable). */
function contains(node: DashaNode, nowMs: number): boolean {
  const s = instant(node.startIso);
  const e = instant(node.endIso);
  if (s === null || e === null) return false;
  return nowMs >= s && nowMs < e;
}

/**
 * The keys of the running period at each level, deepest-first traversal:
 * e.g. ["2", "2.1", "2.1.0"] for the active maha→antar→pratyantar. Empty when
 * `now` lies outside the whole timeline (never guessed). Pure — `now` is
 * injected so callers/tests are deterministic.
 */
export function findActivePath(tree: DashaNode[], now: Date): string[] {
  const nowMs = now.getTime();
  const path: string[] = [];
  let level: DashaNode[] = tree;
  // Descend while some node at this level contains `now`.
  // eslint-disable-next-line no-constant-condition
  while (true) {
    const hit = level.find((n) => contains(n, nowMs));
    if (!hit) break;
    path.push(hit.key);
    if (hit.children.length === 0) break;
    level = hit.children;
  }
  return path;
}

/** Convenience: a Set of active keys for O(1) highlight lookups in a renderer. */
export function activeKeySet(tree: DashaNode[], now: Date): Set<string> {
  return new Set(findActivePath(tree, now));
}
