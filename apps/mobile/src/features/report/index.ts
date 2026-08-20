/**
 * Report feature barrel.
 *   import { ReportView } from '@/features/report';
 *
 * A display-only presentation layer over a validated Astrova report. It never
 * computes or invents astrology — the engine and its contract are the source of
 * truth; these modules only read and lay out what the engine produced.
 */
export { ReportView, type ReportViewProps } from './ReportView';
export { SectionsOverview } from './SectionsOverview';
export { VerificationCard } from './VerificationCard';
export {
  SECTION_META,
  getSectionStatus,
  getSectionStatuses,
  type SectionMeta,
  type SectionState,
  type SectionStatus,
} from './sections';
export * from './readers';
