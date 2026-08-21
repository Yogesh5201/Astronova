/**
 * The "Ask Astrova" interpretation layer — public shapes.
 *
 * An {@link AstrologyInterpreter} turns a free-form question plus a computed
 * chart into a grounded, human-readable {@link AstrologyAnswer}. There are two
 * implementations behind this one interface (the adapter pattern the platform
 * mandates):
 *
 *   • LocalAstrologyInterpreter  — offline, deterministic, AUTHORITATIVE. It
 *     classifies the question, runs the grounded life-area analyzers over the
 *     engine's own chart, and composes the answer. No network, no fabrication.
 *
 *   • CloudAstrologyInterpreter  — an optional seam that may only *reword* the
 *     facts the local interpreter already produced. It never calculates
 *     astronomy and always falls back to the local answer when unconfigured,
 *     offline, or failing.
 *
 * The binding rule (identical to the rest of Astrova): the deterministic engine
 * is the sole source of planetary facts. Interpretation adds classical meaning
 * and phrasing on top of engine values — it never invents positions, houses,
 * daśās, yogas, dates, or transits.
 */
import type { AstrovaReport } from '@/contract';
import type { LifeArea } from '@/features/analysis';

/** A titled cluster of grounded supporting points in an answer. */
export interface AnswerSection {
  heading: string;
  /** Full sentences, each grounded in an engine value. */
  points: string[];
}

/** How the intent was routed for this answer (surfaced for transparency/UI). */
export interface AnswerRouting {
  primary: LifeArea;
  /** All areas the answer draws on, most-relevant first (includes `primary`). */
  areas: LifeArea[];
  /** Confidence in `primary`, 0–1. */
  confidence: number;
  /** True when the question spans more than one area. */
  multiTopic: boolean;
  /** True when nothing matched and we fell back (or continued prior context). */
  usedFallback: boolean;
}

/**
 * The composed answer to one question. `paragraphs` is the prose reply;
 * `sections` holds the grounded supporting detail; `followUps` are optional
 * tappable next questions. Everything is derived from the chart or is honest
 * about what's missing — nothing here is fabricated.
 */
export interface AstrologyAnswer {
  question: string;
  routing: AnswerRouting;
  /** The prose reply, in short paragraphs. */
  paragraphs: string[];
  /** Grounded supporting detail (significators, timing windows, transits). */
  sections: AnswerSection[];
  /** Optional suggested follow-up questions (free-form; never forced). */
  followUps: string[];
  /** Honest notes about chart data that was absent for this question. */
  notes: string[];
  /** The standing caveat: classical interpretation, not literal prediction. */
  caveat: string;
  /** Which adapter produced the prose: the offline rules engine, or the cloud. */
  source: 'local' | 'cloud';
  /**
   * True when the answer is grounded in a computed chart. False when no chart
   * was available — the answer then explains that a chart is needed rather than
   * inventing one.
   */
  grounded: boolean;
}

/**
 * Rolling conversation context so follow-ups needn't repeat the chart or topic.
 * A bare "Why?" after a career answer stays on career; `now` keeps daśā timing
 * deterministic and testable.
 */
export interface ConversationContext {
  /** Areas discussed in recent turns, oldest → newest. */
  recentAreas?: LifeArea[];
  /** The previous user question (reserved for future disambiguation). */
  lastQuestion?: string;
  /** Clock for timing; defaults to the current time. */
  now?: Date;
}

/**
 * The interpreter contract. Both the offline and cloud adapters implement this,
 * so callers (the Ask Astrova screen) depend only on the interface.
 */
export interface AstrologyInterpreter {
  /** Which adapter this is — useful for UI provenance and tests. */
  readonly kind: 'local' | 'cloud';
  /**
   * Answer a free-form question against a computed chart.
   * @param question free-form user text
   * @param chart    the engine's report envelope, or null if none exists yet
   * @param context  optional rolling conversation context
   */
  answer(
    question: string,
    chart: AstrovaReport | null,
    context?: ConversationContext,
  ): Promise<AstrologyAnswer>;
}
