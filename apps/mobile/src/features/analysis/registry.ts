/**
 * Analyzer registry — the single entry point for life-area analysis.
 *
 * `analyzeArea` dispatches an area to its analyzer (a purpose-built one where it
 * exists, the generic house-and-kāraka analyzer otherwise). `analyzeReport`
 * builds the shared facts from a report first; `analyzeAllAreas` runs every area
 * over one facts build (for a life-areas overview). All are pure, offline, and
 * deterministic given `now`.
 */
import type { AstrovaReport } from '@/contract';
import type { AreaReading, LifeArea } from './types';
import { LIFE_AREAS } from './types';
import { buildChartFacts, type ChartFacts } from './facts';
import { SPECIAL_ANALYZERS, analyzeGenericArea } from './areas';

/** Analyze a single area from prebuilt {@link ChartFacts}. */
export function analyzeArea(
  area: LifeArea,
  facts: ChartFacts,
  now: Date = new Date(),
): AreaReading {
  const special = SPECIAL_ANALYZERS[area];
  return special ? special(facts, now) : analyzeGenericArea(area, facts, now);
}

/** Build facts from a validated report and analyze one area. */
export function analyzeReport(
  report: AstrovaReport,
  area: LifeArea,
  now: Date = new Date(),
): AreaReading {
  return analyzeArea(area, buildChartFacts(report), now);
}

/** Analyze every area over a single facts build, in display order. */
export function analyzeAllAreas(report: AstrovaReport, now: Date = new Date()): AreaReading[] {
  const facts = buildChartFacts(report);
  return LIFE_AREAS.map((area) => analyzeArea(area, facts, now));
}
