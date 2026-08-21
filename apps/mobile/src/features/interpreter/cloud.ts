/**
 * CloudAstrologyInterpreter — an OPTIONAL adapter that may only *reword* the
 * grounded answer the offline engine already produced.
 *
 * Hard architectural rules (enforced by construction here):
 *   1. The local interpreter runs FIRST and is authoritative. The cloud never
 *      sees raw birth data and is never asked to calculate anything —
 *      positions, houses, daśās, yogas, dates and transits all come from the
 *      engine, packaged as the already-grounded {@link AstrologyAnswer}.
 *   2. The cloud may replace only the prose (`paragraphs`) and, optionally, the
 *      suggested `followUps`. The grounded `sections`, `notes`, `caveat`, and
 *      `grounded` flag are carried over from the local answer untouched, so the
 *      cloud cannot introduce, drop, or contradict a chart fact.
 *   3. If the transport is unconfigured, offline, or errors — or if the chart
 *      wasn't grounded in the first place — the local answer is returned as-is.
 *      Core astrology never fails because a cloud service is unavailable.
 *
 * The transport itself is dependency-injected and lives outside this module (no
 * network code here), which keeps the whole feature offline-safe and testable.
 */
import type {
  AnswerRouting,
  AstrologyAnswer,
  AstrologyInterpreter,
  ConversationContext,
} from './types';
import type { AstrovaReport } from '@/contract';

/** The facts-only payload handed to the cloud. It gets the grounded answer, nothing more. */
export interface CloudRewordRequest {
  question: string;
  routing: AnswerRouting;
  /**
   * The complete grounded answer the offline engine produced. This is the ONLY
   * factual substance the cloud may draw on — it must rephrase within these
   * facts and must not add astrological claims beyond them.
   */
  grounded: AstrologyAnswer;
}

/** What the cloud returns: reworded prose, and optionally reworded follow-ups. */
export interface CloudRewordResult {
  paragraphs: string[];
  followUps?: string[];
}

/**
 * The injectable transport. Implementations live in the app shell (e.g. an HTTP
 * client to the Astrova API's interpretation endpoint). Kept minimal so the
 * interpreter stays offline-safe and unit-testable with a fake.
 */
export interface CloudInterpreterTransport {
  /** True when the cloud service is configured and reachable. */
  isAvailable(): boolean | Promise<boolean>;
  /** Reword the grounded facts into flowing prose. Must not add new facts. */
  reword(request: CloudRewordRequest): Promise<CloudRewordResult>;
}

/** Keep only non-empty trimmed strings; return null if nothing usable remains. */
function cleanStrings(items: unknown): string[] | null {
  if (!Array.isArray(items)) return null;
  const out: string[] = [];
  const seen = new Set<string>();
  for (const item of items) {
    if (typeof item !== 'string') continue;
    const t = item.trim();
    if (t.length === 0 || seen.has(t)) continue;
    seen.add(t);
    out.push(t);
  }
  return out.length > 0 ? out : null;
}

export class CloudAstrologyInterpreter implements AstrologyInterpreter {
  readonly kind = 'cloud' as const;

  constructor(
    private readonly local: AstrologyInterpreter,
    private readonly transport: CloudInterpreterTransport,
  ) {}

  async answer(
    question: string,
    chart: AstrovaReport | null,
    context?: ConversationContext,
  ): Promise<AstrologyAnswer> {
    // Authoritative, always computed first and offline.
    const base = await this.local.answer(question, chart, context);

    // Nothing grounded to talk about → don't involve the cloud at all.
    if (!base.grounded) return base;

    try {
      const available = await this.transport.isAvailable();
      if (!available) return base;

      const reworded = await this.transport.reword({
        question,
        routing: base.routing,
        grounded: base,
      });

      const paragraphs = cleanStrings(reworded.paragraphs) ?? base.paragraphs;
      const followUps = cleanStrings(reworded.followUps)?.slice(0, 4) ?? base.followUps;

      // Reword prose + follow-ups only. Grounded facts and the caveat are the
      // local engine's and are carried over verbatim.
      return {
        ...base,
        paragraphs,
        followUps,
        source: 'cloud',
      };
    } catch {
      // Any failure: return the offline answer. Core astrology never breaks.
      return base;
    }
  }
}
