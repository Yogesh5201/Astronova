/**
 * TypeScript types for the Astrova composite-report envelope.
 *
 * This is the COMPILE-TIME view of the same boundary that `report_contract.py`
 * enforces at runtime in Python and that {@link validateReport} enforces at
 * runtime here. It describes the shape of the document emitted by
 * `service.full_report` — the boundary consumed by the reviewed rule engine, the
 * AI interpretation layer (Phase 4), the React Native app, and any other
 * TypeScript consumer.
 *
 * SCOPE — mirrors the Python contract exactly:
 *  - These types model the stable OUTER envelope only.
 *  - Each engine's section payload is intentionally typed loosely (it carries its
 *    own `conventions` object and owns its own contract via that engine's tests).
 *    The envelope guarantees only that a section either ran (carrying
 *    `conventions`) or was honestly reported `{ available: false, reason }`.
 *  - The chart body is modelled coarsely; `contract.py` owns the full chart
 *    contract. Extra keys on the chart are allowed.
 *
 * Structural validity says NOTHING about astrological verification: a fully
 * type-valid report may still carry sections pending stage-1 independent
 * cross-check — that status lives in {@link ReportVerification} and each engine's
 * own `conventions`.
 */
import type { DerivedSection } from "./version.ts";

/** Any JSON-shaped value. */
export type Json =
  | null
  | boolean
  | number
  | string
  | Json[]
  | { [key: string]: Json };

/** A JSON object (the common case for the loosely-typed envelope leaves). */
export type JsonObject = { [key: string]: Json };

/**
 * The composite report's own `conventions` block. `system` and `report_version`
 * are frozen constants; a report whose composite conventions carry any other
 * values does not conform.
 */
export interface CompositeConventions {
  readonly system: "astrova_composite_report";
  readonly report_version: 1;
  readonly scope: string;
  /** Exactly the known derived sections, in order. */
  readonly sections: readonly DerivedSection[];
  readonly verification: string;
}

/**
 * Coarse view of the chart body. The full contract is owned by `contract.py`;
 * here only presence and shape of the top-level keys are guaranteed. Additional
 * keys (the rest of the StructuredChart) are permitted.
 */
export interface ReportChart {
  readonly birth: JsonObject;
  readonly meta: JsonObject;
  readonly ascendant: JsonObject;
  readonly midheaven: JsonObject;
  readonly planets: readonly Json[];
  readonly houses: readonly Json[];
  /** Vimshottari timeline; `null` for a bare positional chart. */
  readonly dashas?: Json;
  // Extra chart keys are permitted. The value type includes `readonly Json[]`
  // so the readonly-array fields above (`planets`, `houses`) conform to this
  // index signature — the envelope is immutable, and additional StructuredChart
  // keys may themselves be readonly arrays. This is a compile-time consistency
  // fix only: the runtime shape and its validation (validate.ts / contract.py,
  // which reference neither this interface nor `Json`) are unchanged.
  readonly [key: string]: Json | readonly Json[] | undefined;
}

/** A section that its engine could not compute for this chart — reported
 * honestly, never fabricated. */
export interface SectionUnavailable {
  readonly available: false;
  readonly reason: string;
}

/**
 * A section whose engine ran. Every derived engine's service output carries a
 * `conventions` object; the envelope requires its presence but does not inspect
 * the rest of the payload (owned by that engine).
 */
export interface EngineSection {
  readonly conventions: JsonObject;
  readonly [key: string]: Json | undefined;
}

/** One entry in the `sections` map. */
export type ReportSection = EngineSection | SectionUnavailable;

/** Type guard: is this section an honest unavailability marker? */
export function isSectionUnavailable(s: ReportSection): s is SectionUnavailable {
  return (
    typeof s === "object" &&
    s !== null &&
    "available" in s &&
    (s as { available: unknown }).available === false
  );
}

/** A deferred yoga/feature the deterministic layer will not fabricate. */
export interface DeferredEntry {
  readonly section: DerivedSection;
  readonly name: string | null;
  readonly reason: string | null;
}

/** Per-section roll-up inside the aggregated verification block. */
export interface PerSectionVerification {
  readonly section: DerivedSection;
  readonly system: string | null;
  readonly pending_stage1_crosscheck: boolean;
  readonly verification?: string;
  readonly undisputed_asserted?: Json;
  readonly convention_flagged?: Json;
  readonly deferred?: readonly Json[];
}

/**
 * The aggregated verification block. `pending_stage1_crosscheck` lists the
 * sections whose conventions are not yet independently cross-checked; a
 * structurally valid report can still have a non-empty list here.
 */
export interface ReportVerification {
  readonly note: string;
  readonly pending_stage1_crosscheck: readonly DerivedSection[];
  readonly deferred: readonly DeferredEntry[];
  readonly per_section: readonly PerSectionVerification[];
}

/**
 * The full composite-report envelope. Note `sections` is a PARTIAL map: a report
 * may carry only a subset of sections (when `include=`/`--sections` was used).
 */
export interface AstrovaReport {
  readonly report_version: 1;
  readonly conventions: CompositeConventions;
  readonly chart: ReportChart;
  readonly sections: Partial<Record<DerivedSection, ReportSection>>;
  readonly highlights: readonly string[];
  readonly verification: ReportVerification;
}
