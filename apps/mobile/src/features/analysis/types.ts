/**
 * Shared types for the offline life-area analysis framework.
 *
 * An *analysis* takes a chart the deterministic engine already computed and
 * produces a grounded, classical reading of one life area (career, marriage,
 * health, …). Nothing here computes astronomy: analyzers only interpret the
 * engine's own positions, houses, dignities, daśās and transits using fixed
 * classical Jyotiṣa rules, and they always say so. When a fact the engine would
 * have supplied is absent, the reading records an honest "missing" note instead
 * of inventing it — the same never-fabricate rule the rest of Astrova follows.
 *
 * This generalizes the proven single-instance career reading into a registry of
 * areas, so free-form questions
 * ("what does my chart say about marriage?") can be routed to the right reading.
 */

/**
 * The life areas the framework can analyze. `general` is the whole-chart
 * overview and the fallback when a question doesn't map to a specific area;
 * `timing` answers "when" questions from the Vimśottarī daśā timeline.
 */
export type LifeArea =
  | 'career'
  | 'finance'
  | 'relationship'
  | 'education'
  | 'family'
  | 'children'
  | 'health'
  | 'travel'
  | 'business'
  | 'spirituality'
  | 'personality'
  | 'life_purpose'
  | 'timing'
  | 'general';

/** All life areas, in a stable display order (general/timing last). */
export const LIFE_AREAS: readonly LifeArea[] = [
  'career',
  'finance',
  'relationship',
  'education',
  'family',
  'children',
  'health',
  'travel',
  'business',
  'spirituality',
  'personality',
  'life_purpose',
  'timing',
  'general',
] as const;

/**
 * The canonical output of an analyzer. Deliberately the same shape as the
 * proven career reading (intro / significators / timing / transits / missing /
 * caveat) plus an `area` tag and display `title`, so the existing card renderer
 * generalizes to every area with no behavioural change, and the interpreter can
 * compose a conversational answer from the same fields.
 *
 * Every string in `significators`, `timing`, and `transits` is a complete
 * sentence grounded in an engine value. Blocks that have nothing to say are
 * empty arrays (the renderer simply omits them) — the reading never pads itself.
 */
export interface AreaReading {
  area: LifeArea;
  /** Human title for the area, e.g. "Career & work". */
  title: string;
  /**
   * False only when the chart lacks both houses and planets — there is nothing
   * to read. Otherwise true, even if some blocks are sparse (those get honest
   * `missing` notes rather than blocking the whole reading).
   */
  available: boolean;
  /** One-line framing of what this reading covers. */
  intro: string;
  /** Grounded facts about the significators of this area (full sentences). */
  significators: string[];
  timingIntro?: string;
  /** Current + upcoming classical daśā windows relevant to this area. */
  timing: string[];
  transitsIntro?: string;
  /** Jupiter/Saturn gochara notes — empty unless the report carried gochara. */
  transits: string[];
  /** Honest notes about what the chart didn't include for this area. */
  missing: string[];
  /** The standing caveat: classical interpretation, not literal prediction. */
  caveat: string;
}

/**
 * An analyzer interprets one life area from a pre-built {@link ChartFacts}
 * context. `now` is injected so timing is deterministic and testable. Pure and
 * offline: no network, no engine calls, no fabrication.
 */
export type Analyzer = (facts: import('./facts').ChartFacts, now: Date) => AreaReading;
