/**
 * @astrova/core — the TypeScript boundary package for the Astrova composite
 * report.
 *
 * This package is the compile-time + runtime mirror, in TypeScript, of the frozen
 * Python contract in `services/ephemeris/astrova_ephemeris/report_contract.py`.
 * It gives every TypeScript consumer (the React Native app, the Phase-4 AI
 * interpretation layer, tooling) the SAME view of the boundary the Python engine
 * enforces:
 *
 *  - types (report.ts) — the compile-time shape of a `service.full_report` result;
 *  - a runtime validator (validate.ts) — `validateReport` / `assertValidReport`,
 *    proven byte-for-byte identical to the Python validator by a cross-language
 *    agreement test;
 *  - the pinned version + section universe (version.ts);
 *  - the error type thrown on contract failure (errors.ts).
 *
 * Design invariant (mirrors the whole project): this package NEVER computes or
 * invents astronomical or astrological data. It only describes and checks the
 * SHAPE of what the deterministic engine produced. A structurally valid report
 * may still carry sections pending stage-1 independent cross-check — validity here
 * says nothing about astrological verification.
 */

// Pinned contract version + the derived-section universe.
export {
  REPORT_CONTRACT_VERSION,
  DERIVED_SECTIONS,
  DERIVED_SECTION_SET,
  isDerivedSection,
} from "./version.ts";
export type { DerivedSection } from "./version.ts";

// Compile-time types for the envelope.
export type {
  Json,
  JsonObject,
  CompositeConventions,
  ReportChart,
  SectionUnavailable,
  EngineSection,
  ReportSection,
  DeferredEntry,
  PerSectionVerification,
  ReportVerification,
  AstrovaReport,
} from "./report.ts";
export { isSectionUnavailable } from "./report.ts";

// Runtime validator + machine-readable schema/conventions.
export {
  validateReport,
  isValidReport,
  assertValidReport,
  schema,
  conventions,
} from "./validate.ts";
export type { Spec } from "./validate.ts";

// Error types.
export { AstrovaError, ReportContractError } from "./errors.ts";
