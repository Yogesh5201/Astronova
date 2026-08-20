/**
 * Presentation metadata for the seven derived sections, plus a classifier for
 * whether a given report actually carries each one.
 *
 * The section *universe* and its order are owned by @astrova/core
 * (DERIVED_SECTIONS); this module only attaches human-friendly titles/blurbs
 * and reads availability. A section can be:
 *   - included    — the engine produced it;
 *   - unavailable — the engine explicitly marked it `{available:false, reason}`
 *                   (e.g. gochara on a natal-only request) — an honest signal,
 *                   surfaced verbatim, never hidden;
 *   - absent      — not present in this report at all.
 */
import { DERIVED_SECTIONS, isSectionUnavailable, type DerivedSection } from '@/contract';
import type { AstrovaReport } from '@/contract';

export interface SectionMeta {
  key: DerivedSection;
  title: string;
  blurb: string;
}

const META: Record<DerivedSection, { title: string; blurb: string }> = {
  vargas: {
    title: 'Divisional charts',
    blurb: 'Shodasavarga — the sixteen harmonic charts (D1–D60).',
  },
  aspects: {
    title: 'Aspects',
    blurb: 'Graha drishti — planetary sight and special aspects.',
  },
  dignities: {
    title: 'Dignities',
    blurb: 'Exaltation, debilitation, and planetary friendships.',
  },
  ashtakavarga: {
    title: 'Ashtakavarga',
    blurb: 'Bindu strength tables across the twelve signs.',
  },
  shadbala: {
    title: 'Shadbala',
    blurb: 'The six-fold measure of planetary strength.',
  },
  yogas: {
    title: 'Yogas & doshas',
    blurb: 'Notable planetary combinations detected in the chart.',
  },
  gochara: {
    title: 'Transits',
    blurb: 'Gochara — current transits over the natal chart.',
  },
};

/** Section metadata in the canonical engine order. */
export const SECTION_META: SectionMeta[] = DERIVED_SECTIONS.map((key) => ({
  key,
  title: META[key].title,
  blurb: META[key].blurb,
}));

export type SectionState = 'included' | 'unavailable' | 'absent';

export interface SectionStatus {
  meta: SectionMeta;
  state: SectionState;
  /** Engine-provided reason when `state === 'unavailable'`. */
  reason?: string;
}

/** Classify one section's presence in a report. */
export function getSectionStatus(report: AstrovaReport, key: DerivedSection): SectionStatus {
  const meta: SectionMeta = { key, title: META[key].title, blurb: META[key].blurb };
  const section = report.sections?.[key];
  if (section === undefined || section === null) {
    return { meta, state: 'absent' };
  }
  if (isSectionUnavailable(section)) {
    const reason =
      typeof (section as { reason?: unknown }).reason === 'string'
        ? (section as { reason: string }).reason
        : undefined;
    return { meta, state: 'unavailable', reason };
  }
  return { meta, state: 'included' };
}

/** Classify all seven sections, in canonical order. */
export function getSectionStatuses(report: AstrovaReport): SectionStatus[] {
  return DERIVED_SECTIONS.map((key) => getSectionStatus(report, key));
}
