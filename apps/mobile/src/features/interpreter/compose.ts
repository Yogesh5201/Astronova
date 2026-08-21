/**
 * Pure composition: turn a routing decision plus the grounded life-area
 * {@link AreaReading}s into an {@link AstrologyAnswer}.
 *
 * This is deliberately structural, not generative. Every sentence it places in
 * the answer comes verbatim from a reading the analyzers already grounded in
 * engine values; compose only *arranges* them (lead paragraph, supporting
 * sections, follow-ups) and never asserts a new astrological claim. That keeps
 * the offline interpreter honest by construction, and gives the optional cloud
 * rewriter a fixed factual substrate it may rephrase but not exceed.
 */
import type { AreaReading, LifeArea } from '@/features/analysis';
import { AREA_NOUN, AREA_TITLE } from '@/features/analysis';
import type { AnswerRouting, AnswerSection, AstrologyAnswer } from './types';

/**
 * Conversational follow-up prompts per area. These are suggestions the user can
 * tap or ignore — never a fixed menu. They point back into the same grounded
 * analyzers, so every follow-up is itself answerable offline.
 */
export const AREA_FOLLOWUPS: Record<LifeArea, string[]> = {
  career: [
    'When is my strongest career period?',
    'Is this a good year to change jobs?',
    'What does my current daśā mean for work?',
  ],
  finance: [
    'When are my strongest financial periods?',
    'What does my chart say about savings versus expenditure?',
    'Which daśā supports financial gain?',
  ],
  relationship: [
    'When is marriage most likely in my chart?',
    'What does Venus indicate for my relationships?',
    'How do my current periods affect partnership?',
  ],
  education: [
    'Which periods favour study and exams?',
    'What do Mercury and Jupiter say about learning?',
    'Is higher education well supported in my chart?',
  ],
  family: [
    'What does my chart say about home and property?',
    'How are family relationships indicated?',
    'Which periods affect family matters?',
  ],
  children: [
    'When do the periods for children become active?',
    'What does Jupiter indicate for progeny?',
    'What does the 5th house say in my chart?',
  ],
  health: [
    'Which periods call for extra care of health?',
    'What do the 1st, 6th and 8th houses indicate?',
    'How is my vitality shown in the chart?',
  ],
  travel: [
    'When are travel or relocation periods active?',
    'Does my chart favour foreign opportunities?',
    'What do the 9th and 12th houses indicate?',
  ],
  business: [
    'Is my chart better suited to business or a job?',
    'When are enterprise periods active?',
    'What do the 7th and 10th houses say about business?',
  ],
  spirituality: [
    'What does my chart say about dharma and practice?',
    'Which periods deepen spiritual life?',
    'What do Jupiter and Ketu indicate here?',
  ],
  personality: [
    'What does my Moon say about my mind?',
    'How does my ascendant shape my temperament?',
    'What are my chart’s natural strengths?',
  ],
  life_purpose: [
    'What do the 10th and 9th houses say about my path?',
    'How does the Sun indicate my direction?',
    'Which periods bring my purpose forward?',
  ],
  timing: [
    'What major period am I in right now?',
    'What is my next mahādaśā?',
    'Which upcoming years look most significant?',
  ],
  general: [
    'What stands out most in my chart?',
    'What does my current daśā mean?',
    'Tell me about my personality',
  ],
};

/** A gentle cross-link into a secondary area, phrased from its short noun. */
function crossLink(area: LifeArea): string {
  return `Tell me about my ${AREA_NOUN[area]}`;
}

/** Dedupe while preserving first-seen order; drop empties. */
function uniq(items: string[]): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const item of items) {
    const t = item.trim();
    if (t.length === 0 || seen.has(t)) continue;
    seen.add(t);
    out.push(t);
  }
  return out;
}

/** Build the suggested follow-ups: primary area prompts + secondary cross-links. */
function buildFollowUps(routing: AnswerRouting): string[] {
  const secondaries = routing.areas.filter((a) => a !== routing.primary);
  return uniq([
    ...AREA_FOLLOWUPS[routing.primary],
    ...secondaries.map(crossLink),
  ]).slice(0, 4);
}

/**
 * Compose the final answer. `readings` must be aligned to `routing.areas`
 * (primary first). When the primary reading isn't available (no chart data),
 * the answer honestly says a chart is needed instead of inventing one.
 */
export function composeAnswer(
  question: string,
  routing: AnswerRouting,
  readings: AreaReading[],
  source: 'local' | 'cloud' = 'local',
): AstrologyAnswer {
  const primary = readings[0];
  const caveat = primary?.caveat ?? '';

  // No chart data → honest, non-fabricated response.
  if (!primary || !primary.available) {
    return {
      question,
      routing,
      paragraphs: [
        `To read your chart for ${AREA_TITLE[routing.primary].toLowerCase()}, I need your ` +
          'birth chart calculated first — your birth date, time, and place. Once the chart ' +
          'is in place, I can answer this directly from it.',
      ],
      sections: [],
      followUps: [],
      notes: primary?.missing ?? ['No chart was available to read.'],
      caveat,
      source,
      grounded: false,
    };
  }

  const paragraphs: string[] = [primary.intro];
  if (routing.multiTopic) {
    const titles = routing.areas.map((a) => AREA_TITLE[a].toLowerCase());
    const list =
      titles.length <= 2
        ? titles.join(' and ')
        : `${titles.slice(0, -1).join(', ')}, and ${titles[titles.length - 1]}`;
    paragraphs.push(
      `Your question touches more than one area — ${list} — so here is what the chart shows for each.`,
    );
  }

  const sections: AnswerSection[] = [];
  const notes: string[] = [];

  // Primary area: full detail (significators, timing, transits).
  if (primary.significators.length > 0) {
    sections.push({ heading: `What your chart shows — ${primary.title}`, points: primary.significators });
  }
  if (primary.timing.length > 0) {
    sections.push({ heading: 'Timing', points: primary.timing });
  }
  if (primary.transits.length > 0) {
    sections.push({ heading: 'Current transits', points: primary.transits });
  }
  notes.push(...primary.missing);

  // Secondary areas (multi-topic): a compact section each — significators only.
  for (let i = 1; i < readings.length; i++) {
    const r = readings[i];
    if (!r.available) {
      notes.push(...r.missing);
      continue;
    }
    const points = r.significators.slice(0, 4);
    if (points.length > 0) {
      sections.push({ heading: r.title, points });
    }
    notes.push(...r.missing);
  }

  return {
    question,
    routing,
    paragraphs: uniq(paragraphs),
    sections,
    followUps: buildFollowUps(routing),
    notes: uniq(notes),
    caveat,
    source,
    grounded: true,
  };
}
