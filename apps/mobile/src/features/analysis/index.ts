/**
 * Analysis feature barrel — grounded, offline life-area readings.
 *
 *   import { analyzeReport, analyzeAllAreas, type AreaReading } from '@/features/analysis';
 *
 * Every reading INTERPRETS a chart the deterministic engine already computed,
 * using fixed classical Jyotiṣa rules. Nothing here computes positions, calls the
 * network, or predicts literal dates — it surfaces classical meaning and
 * traditional timing windows over the engine's own values, degrades gracefully
 * when data is absent, and always closes with an honest caveat.
 */
export type { AreaReading, LifeArea, Analyzer } from './types';
export { LIFE_AREAS } from './types';
export { buildChartFacts, type ChartFacts } from './facts';
export { analyzeArea, analyzeReport, analyzeAllAreas } from './registry';
export { AREA_TITLE, AREA_NOUN } from './vedic';
export {
  classifyIntent,
  classifyPrimaryArea,
  AREA_CUES,
  EXCLUSION_MARKERS,
  type IntentResult,
  type IntentMatch,
  type AreaCues,
} from './intent';
