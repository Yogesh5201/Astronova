/**
 * Pinned envelope version + the section universe.
 *
 * These MUST track the Python source of truth (`report.REPORT_VERSION` and
 * `report.DERIVED_SECTIONS` in services/ephemeris/astrova_ephemeris). They are
 * duplicated here as the TypeScript side of the same frozen contract; the
 * cross-language agreement test (test/agreement.ts) fails loudly if either drifts
 * from what the Python validator enforces, so this file cannot silently rot.
 */

/** The composite-report envelope version this package mirrors. */
export const REPORT_CONTRACT_VERSION = 1 as const;

/**
 * The seven derived-engine sections a composite report may carry, in the exact
 * order `report.DERIVED_SECTIONS` declares them (gochara last — it needs a
 * transit chart). A report may carry a *subset* when `include=`/`--sections`
 * was used at composition time.
 */
export const DERIVED_SECTIONS = [
  "vargas",
  "aspects",
  "dignities",
  "ashtakavarga",
  "shadbala",
  "yogas",
  "gochara",
] as const;

/** One of the known section keys. */
export type DerivedSection = (typeof DERIVED_SECTIONS)[number];

/** Set form for fast membership checks (mirrors `key in DERIVED_SECTIONS`). */
export const DERIVED_SECTION_SET: ReadonlySet<string> = new Set(DERIVED_SECTIONS);

/** True iff `key` is one of the known derived-section keys. */
export function isDerivedSection(key: string): key is DerivedSection {
  return DERIVED_SECTION_SET.has(key);
}
