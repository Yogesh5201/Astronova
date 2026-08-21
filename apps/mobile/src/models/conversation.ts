/**
 * Conversation + Message models for "Ask Astrova".
 *
 * A conversation is a thread of turns about (optionally) a specific saved chart
 * and profile. Each assistant turn stores the FULL grounded {@link AstrologyAnswer}
 * the offline interpreter produced, so the thread re-renders faithfully after an
 * app restart — sections, timing, transits, follow-ups and the caveat included —
 * with no recomputation and, crucially, without needing the network or even the
 * chart at render time. Nothing here is ever fabricated: the assistant payload is
 * exactly what the engine-grounded interpreter returned.
 *
 * Type note: `Message.answer` is a TYPE-ONLY import of the interpreter's public
 * answer shape. It is erased at compile time, so this introduces no runtime
 * dependency or import cycle (models stay a leaf at runtime) — it just keeps the
 * persisted turn identical to what the interpreter emits, with no shape drift.
 */
import type { AstrologyAnswer } from '@/features/interpreter';

export type MessageRole = 'user' | 'assistant';

/** One turn in a thread. */
export interface Message {
  id: string;
  role: MessageRole;
  /** User's raw text, or the assistant's lead prose (plain-text fallback/preview). */
  text: string;
  createdAt: string; // ISO
  /**
   * Present on assistant turns: the complete grounded answer, kept verbatim for
   * faithful offline re-render. Absent on user turns.
   */
  answer?: AstrologyAnswer;
}

/** Fields supplied when appending a turn. */
export interface NewMessageInput {
  role: MessageRole;
  text: string;
  answer?: AstrologyAnswer;
}

/** Conversation metadata (no messages — see {@link ConversationRecord}). */
export interface Conversation {
  id: string;
  /** Optional link to the profile/chart this thread is about. */
  profileId?: string;
  chartId?: string;
  /** Short human title, derived from the opening question. */
  title: string;
  createdAt: string; // ISO
  updatedAt: string; // ISO
}

/** The full persisted thread: metadata + ordered messages (oldest → newest). */
export interface ConversationRecord extends Conversation {
  messages: Message[];
}

/** Lightweight list entry (the on-device conversation index). */
export interface ConversationSummary {
  id: string;
  profileId?: string;
  chartId?: string;
  title: string;
  createdAt: string;
  updatedAt: string;
  messageCount: number;
  /** First ~80 chars of the most recent message, for the list UI. */
  lastMessagePreview?: string;
}

/** What the caller supplies to start a new conversation. */
export interface NewConversationInput {
  profileId?: string;
  chartId?: string;
  /** Optional explicit title; otherwise derived on first message. */
  title?: string;
}

const DEFAULT_TITLE = 'New conversation';
const TITLE_MAX = 60;
const PREVIEW_MAX = 80;

/** Collapse whitespace and clip to `max` chars with an ellipsis. */
function clip(text: string, max: number): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  if (flat.length <= max) return flat;
  return `${flat.slice(0, max - 1).trimEnd()}…`;
}

/** Derive a thread title from the opening question (or a neutral default). */
export function deriveTitle(firstQuestion: string): string {
  const title = clip(firstQuestion, TITLE_MAX);
  return title.length > 0 ? title : DEFAULT_TITLE;
}

/** Build the list summary for a conversation record. */
export function summarizeConversation(record: ConversationRecord): ConversationSummary {
  const last = record.messages[record.messages.length - 1];
  return {
    id: record.id,
    profileId: record.profileId,
    chartId: record.chartId,
    title: record.title,
    createdAt: record.createdAt,
    updatedAt: record.updatedAt,
    messageCount: record.messages.length,
    lastMessagePreview: last ? clip(last.text, PREVIEW_MAX) : undefined,
  };
}
