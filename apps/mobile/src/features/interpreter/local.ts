/**
 * LocalAstrologyInterpreter — the offline, deterministic, AUTHORITATIVE adapter.
 *
 * Pipeline (all offline, no LLM, no network):
 *
 *   question → classifyIntent → life-area routing
 *            → buildChartFacts(chart) → analyzeArea per routed area
 *            → composeAnswer → grounded AstrologyAnswer
 *
 * Every claim in the answer traces to an engine value via the analyzers. When
 * no chart is supplied, it says so honestly rather than inventing one. When a
 * question carries no topic signal (a bare "Why?" follow-up), it continues the
 * most recent area from conversation context so the user needn't repeat
 * themselves — the conversational-continuity requirement, met without a model.
 */
import {
  analyzeArea,
  buildChartFacts,
  classifyIntent,
} from '@/features/analysis';
import type { AstrovaReport } from '@/contract';
import { composeAnswer } from './compose';
import type {
  AnswerRouting,
  AstrologyAnswer,
  AstrologyInterpreter,
  ConversationContext,
} from './types';

export class LocalAstrologyInterpreter implements AstrologyInterpreter {
  readonly kind = 'local' as const;

  async answer(
    question: string,
    chart: AstrovaReport | null,
    context?: ConversationContext,
  ): Promise<AstrologyAnswer> {
    const now = context?.now ?? new Date();
    const intent = classifyIntent(question);

    let routing: AnswerRouting = {
      primary: intent.primary,
      areas: intent.areas.map((a) => a.area),
      confidence: intent.confidence,
      multiTopic: intent.multiTopic,
      usedFallback: intent.usedFallback,
    };

    // Conversational continuity: a low-signal follow-up ("Why?", "Tell me
    // more") inherits the most recent area instead of collapsing to a generic
    // overview. Only when the classifier itself found nothing.
    if (intent.usedFallback && context?.recentAreas && context.recentAreas.length > 0) {
      const last = context.recentAreas[context.recentAreas.length - 1];
      routing = {
        primary: last,
        areas: [last],
        confidence: 0.4,
        multiTopic: false,
        usedFallback: true,
      };
    }

    if (!chart) {
      // Compose with no readings → the honest "chart needed" answer.
      return composeAnswer(question, routing, [], 'local');
    }

    const facts = buildChartFacts(chart);
    const readings = routing.areas.map((area) => analyzeArea(area, facts, now));
    return composeAnswer(question, routing, readings, 'local');
  }
}
