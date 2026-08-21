/**
 * Conversation-context helpers for "Ask Astrova".
 *
 * The interpreter accepts a rolling {@link ConversationContext} so a follow-up
 * needn't repeat the chart or the topic — a bare "Why?" after a career answer
 * stays on career. The interpreter reads `recentAreas` (oldest → newest) and, on
 * a low-signal follow-up, inherits the LAST entry. These pure helpers build that
 * trail, both incrementally (after each answer) and from a reloaded thread (so
 * continuity survives an app restart, fully offline).
 *
 * This module is deliberately free of React and I/O so it can be unit-tested
 * headlessly and reused by both route screens.
 */
import type { LifeArea } from '@/features/analysis';
import type { AstrologyAnswer, ConversationContext } from '@/features/interpreter';
import type { Message } from '@/models';

/** How many recent primary areas to retain for continuity. */
export const MAX_RECENT_AREAS = 8;

/** Collapse runs of the same area to a single entry (keeps the trail tidy). */
function collapseConsecutive(areas: LifeArea[]): LifeArea[] {
  const out: LifeArea[] = [];
  for (const a of areas) {
    if (out.length === 0 || out[out.length - 1] !== a) out.push(a);
  }
  return out;
}

/** Keep only the most recent `max` entries. */
function capTail<T>(items: T[], max: number): T[] {
  return items.length <= max ? items : items.slice(items.length - max);
}

/**
 * Extend the context after an answer. Appends the answer's PRIMARY area as the
 * newest entry (that's what the interpreter's continuity logic reads), records
 * the question, and carries the clock through for deterministic timing.
 */
export function nextContext(
  prev: ConversationContext | undefined,
  answer: AstrologyAnswer,
  now?: Date,
): ConversationContext {
  const prevAreas = prev?.recentAreas ?? [];
  const recentAreas = capTail(
    collapseConsecutive([...prevAreas, answer.routing.primary]),
    MAX_RECENT_AREAS,
  );
  return { recentAreas, lastQuestion: answer.question, now };
}

/**
 * Rebuild context from a loaded thread so reopening a saved conversation
 * restores topic continuity. Walks messages oldest → newest, collecting each
 * grounded assistant turn's primary area and the last user question.
 */
export function buildContextFromHistory(
  messages: Message[],
  now?: Date,
): ConversationContext {
  const areas: LifeArea[] = [];
  let lastQuestion: string | undefined;
  for (const m of messages) {
    if (m.role === 'user' && m.text.trim().length > 0) lastQuestion = m.text;
    if (m.role === 'assistant' && m.answer) areas.push(m.answer.routing.primary);
  }
  return {
    recentAreas: capTail(collapseConsecutive(areas), MAX_RECENT_AREAS),
    lastQuestion,
    now,
  };
}
