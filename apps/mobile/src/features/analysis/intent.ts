/**
 * Offline, rule-based intent classifier for free-form astrology questions.
 *
 * Maps a natural-language question ("will I get married soon?", "should I
 * change my job?", "is this a good year to start a business?") to one or more
 * {@link LifeArea}s with a confidence score, so "Ask Astrova" can route a
 * question to the right grounded analyzer WITHOUT an LLM and WITHOUT a network.
 *
 * Design principles:
 *   • Deterministic and transparent — a fixed, inspectable lexicon of cue words
 *     and phrases per area, scored by weighted matches. No model, no fabrication.
 *   • Multi-topic — a question can activate several areas ("career and
 *     marriage"); all sufficiently-strong areas are returned, most-relevant first.
 *   • Topic-exclusion negation — markers like "instead of", "not about",
 *     "rather than" suppress the excluded topic ("tell me about career, not
 *     marriage") WITHOUT the naive mistake of dropping a topic on ordinary
 *     outcome negation ("will I NOT get a job" is still a career question).
 *   • Honest fallback — when nothing matches, the intent is `general` (the
 *     whole-chart overview) with a low confidence, never a wrong guess.
 *   • Extensible — the cue tables are exported; adding vocabulary (or a whole
 *     new area's cues) needs no code change.
 *
 * This classifier only decides WHICH part of the chart to read. Every actual
 * claim still comes from the deterministic engine via the analyzers.
 */
import type { LifeArea } from './types';

/** A single area the classifier matched, with why and how strongly. */
export interface IntentMatch {
  area: LifeArea;
  /** Raw weighted score from matched cues (after exclusion). */
  score: number;
  /** Cue strings that fired for this area. */
  matched: string[];
}

/** The full result of classifying one question. */
export interface IntentResult {
  /** The single best area to lead with (never undefined; `general` fallback). */
  primary: LifeArea;
  /** Confidence in `primary`, 0–1 (share of evidence, damped by how much). */
  confidence: number;
  /** All relevant areas, most-relevant first; always includes `primary`. */
  areas: IntentMatch[];
  /** True when two or more areas are meaningfully active. */
  multiTopic: boolean;
  /** True when nothing matched and we fell back to `general`. */
  usedFallback: boolean;
  /** Topics that were suppressed by an exclusion marker (for transparency). */
  excluded: LifeArea[];
  /** The normalized question text the classifier actually scored. */
  normalized: string;
}

/** Weighted cue table for an area: `strong` cues weigh 2, `weak` cues weigh 1. */
export interface AreaCues {
  strong: string[];
  weak: string[];
}

const STRONG_WEIGHT = 2;
const WEAK_WEIGHT = 1;

/**
 * The lexicon. Cues may be single words (matched against tokens, with light
 * singular/plural folding) or multi-word phrases (matched as a contiguous
 * sequence). Keep an area's most defining vocabulary in `strong`; put shared or
 * softer signals in `weak`. Overlap between areas is fine — scores accumulate
 * and multi-topic results are expected.
 *
 * Note on the spec's extra intents: `dasha`/`transit` questions route to
 * `timing` (the Vimśottarī timeline is Astrova's timing surface), `yoga` and
 * `compatibility` route to `general`/`relationship` respectively until they get
 * dedicated surfaces, and `property`/`foreign`/`social` fold into the closest
 * existing area. This mapping lives entirely in the cue tables, so it can shift
 * as new areas are added.
 */
export const AREA_CUES: Record<LifeArea, AreaCues> = {
  career: {
    strong: [
      'career', 'job', 'jobs', 'profession', 'professional', 'occupation',
      'employment', 'employer', 'employed', 'promotion', 'promoted', 'appraisal',
      'workplace', 'resign', 'resignation', 'fired', 'layoff', 'laid off',
    ],
    weak: ['work', 'working', 'boss', 'manager', 'role', 'position', 'office'],
  },
  finance: {
    strong: [
      'money', 'finance', 'finances', 'financial', 'wealth', 'wealthy', 'rich',
      'income', 'salary', 'earnings', 'savings', 'profit', 'profits', 'fortune',
      'debt', 'debts', 'loan', 'loans', 'investment', 'investments', 'invest',
    ],
    weak: [
      'earn', 'save', 'gain', 'gains', 'expense', 'expenses', 'prosperity',
      'property', 'real estate', 'assets', 'net worth',
    ],
  },
  relationship: {
    strong: [
      'marriage', 'marry', 'married', 'wedding', 'spouse', 'husband', 'wife',
      'partner', 'relationship', 'relationships', 'love', 'romance', 'romantic',
      'girlfriend', 'boyfriend', 'dating', 'soulmate', 'divorce', 'breakup',
      'engagement', 'engaged',
    ],
    weak: [
      'partnership', 'commitment', 'compatibility', 'compatible', 'match',
      'matching', 'affection', 'crush',
    ],
  },
  education: {
    strong: [
      'education', 'study', 'studies', 'studying', 'student', 'school',
      'college', 'university', 'exam', 'exams', 'degree', 'academic',
      'scholarship', 'admission', 'graduation',
    ],
    weak: ['learn', 'learning', 'course', 'courses', 'subject', 'knowledge'],
  },
  family: {
    strong: [
      'family', 'mother', 'father', 'parents', 'parent', 'sibling', 'siblings',
      'brother', 'sister', 'relatives', 'household', 'ancestors',
    ],
    weak: ['home', 'mom', 'dad', 'domestic', 'kin', 'elders'],
  },
  children: {
    strong: [
      'child', 'children', 'kid', 'kids', 'son', 'daughter', 'baby', 'babies',
      'pregnancy', 'pregnant', 'conceive', 'conception', 'offspring', 'progeny',
      'fertility',
    ],
    weak: ['parenthood', 'childbirth'],
  },
  health: {
    strong: [
      'health', 'healthy', 'illness', 'sick', 'sickness', 'disease', 'disorder',
      'wellbeing', 'wellness', 'vitality', 'medical', 'ailment', 'recovery',
      'surgery', 'chronic',
    ],
    weak: ['body', 'energy', 'stamina', 'strength', 'immunity', 'fitness'],
  },
  travel: {
    strong: [
      'travel', 'travelling', 'traveling', 'trip', 'journey', 'abroad',
      'foreign', 'overseas', 'relocate', 'relocation', 'migrate', 'migration',
      'immigration', 'visa', 'settle abroad',
    ],
    weak: ['move', 'moving', 'pilgrimage', 'distant', 'outside country'],
  },
  business: {
    strong: [
      'business', 'entrepreneur', 'entrepreneurship', 'startup', 'start-up',
      'venture', 'enterprise', 'company', 'firm', 'trade', 'trading',
      'freelance', 'self-employed', 'self employed',
    ],
    weak: ['shop', 'deal', 'dealings', 'partnership venture', 'commerce'],
  },
  spirituality: {
    strong: [
      'spiritual', 'spirituality', 'spiritually', 'moksha', 'liberation',
      'meditation', 'meditate', 'dharma', 'devotion', 'enlightenment', 'mantra',
      'temple', 'guru', 'religion', 'religious', 'mystical', 'divine',
    ],
    weak: ['faith', 'prayer', 'worship', 'ritual', 'karma', 'detachment', 'soul'],
  },
  personality: {
    strong: [
      'personality', 'character', 'temperament', 'who am i', 'my nature',
      'about myself', 'identity', 'my traits', 'mindset', 'my behaviour',
      'my behavior',
    ],
    weak: ['self', 'disposition', 'strengths and weaknesses', 'my attitude'],
  },
  life_purpose: {
    strong: [
      'life purpose', 'purpose of life', 'life direction', 'my calling',
      'my mission', 'why am i here', 'meaning of life', 'my destiny',
      'lifes purpose',
    ],
    weak: ['purpose', 'calling', 'mission', 'destiny', 'path in life'],
  },
  timing: {
    strong: [
      'when', 'dasha', 'dasa', 'mahadasha', 'antardasha', 'maha dasha',
      'time period', 'timing', 'transit', 'transits', 'gochara', 'sade sati',
      'sadesati',
    ],
    weak: [
      'how long', 'what age', 'which year', 'this year', 'next year',
      'coming year', 'good year', 'period', 'phase', 'soon', 'future',
      'currently', 'right now',
    ],
  },
  general: {
    strong: ['yoga', 'yogas', 'raj yoga', 'rajyoga', 'gajakesari'],
    weak: [
      'overall', 'in general', 'my chart', 'whole chart', 'about my chart',
      'summary', 'everything', 'my life', 'my horoscope', 'my kundli',
    ],
  },
};

/**
 * Multi-word topic-exclusion markers. When one precedes an area's cue (within a
 * short window), that cue is suppressed — the user is steering AWAY from the
 * topic ("a business INSTEAD OF a job"; "not interested in marriage").
 */
export const EXCLUSION_MARKERS: string[] = [
  'instead of', 'rather than', 'nothing about', 'apart from',
  'other than', 'except for', 'except', 'besides', 'forget about', 'ignore',
  'not interested in', 'no interest in', 'dont care about', 'do not care about',
  'leaving aside', 'setting aside', 'not asking about',
];

/**
 * Bare negations that exclude a topic ONLY when they sit immediately before it
 * ("career, NOT marriage"). Ordinary outcome negation keeps the topic, because
 * a verb intervenes ("will I NOT GET a job" → "not" is followed by the verb
 * "get", not by the topic word, so career is preserved).
 */
export const BARE_NEGATIONS: string[] = ['not', 'no', 'never', 'neither', 'nor'];

/**
 * Fillers a bare negation may skip over while still counting as adjacent to the
 * topic ("not MY marriage", "not ABOUT career"). Deliberately excludes verbs —
 * a verb after the negation signals outcome negation, not topic exclusion.
 */
const EXCLUSION_FILLERS = new Set<string>([
  'a', 'an', 'the', 'my', 'your', 'our', 'his', 'her', 'their', 'its',
  'about', 'on', 'regarding', 'any', 'of',
]);

/** How many tokens after a phrase exclusion marker fall inside its window. */
const EXCLUSION_WINDOW = 4;

/** Max fillers a bare negation may skip before its target topic word. */
const MAX_FILLER_SKIP = 2;

/** Lowercase, strip punctuation to spaces, collapse runs. Keeps alphanumerics. */
function normalize(question: string): string {
  return question
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, ' ')
    .replace(/\s+/g, ' ')
    .trim();
}

/** Light singular form: drop a trailing plural "s" on longer tokens. */
function singular(token: string): string {
  if (token.length > 3 && token.endsWith('s') && !token.endsWith('ss')) {
    return token.slice(0, -1);
  }
  return token;
}

/**
 * Find the starting token index of a cue in the token list, or -1.
 * Single-word cues fold plurals; multi-word cues match a contiguous sequence.
 */
function findCueIndex(tokens: string[], singulars: string[], cue: string): number {
  const parts = cue.split(' ');
  if (parts.length === 1) {
    for (let i = 0; i < tokens.length; i++) {
      if (tokens[i] === cue || singulars[i] === cue) return i;
    }
    return -1;
  }
  // Multi-word: match each part against token or its singular.
  for (let i = 0; i + parts.length <= tokens.length; i++) {
    let ok = true;
    for (let j = 0; j < parts.length; j++) {
      if (tokens[i + j] !== parts[j] && singulars[i + j] !== parts[j]) {
        ok = false;
        break;
      }
    }
    if (ok) return i;
  }
  return -1;
}

/**
 * Token indices that sit inside an exclusion window (topic to be suppressed).
 *
 * Two mechanisms:
 *   • Phrase markers ("instead of", "nothing about", …) suppress the next
 *     {@link EXCLUSION_WINDOW} tokens — enough to cover "instead of a job".
 *   • Bare negations ("not", "no", …) suppress ONLY the immediately-following
 *     topic word, skipping at most {@link MAX_FILLER_SKIP} articles/possessives
 *     ("not my marriage"). A verb after the negation stops the skip, so ordinary
 *     outcome negation ("not get a job") suppresses nothing and the topic stays.
 */
function excludedIndices(tokens: string[], singulars: string[]): Set<number> {
  const excluded = new Set<number>();

  for (const marker of EXCLUSION_MARKERS) {
    const parts = marker.split(' ');
    const at = findCueIndex(tokens, singulars, marker);
    if (at === -1) continue;
    const from = at + parts.length;
    for (let k = from; k < from + EXCLUSION_WINDOW && k < tokens.length; k++) {
      excluded.add(k);
    }
  }

  for (let i = 0; i < tokens.length; i++) {
    if (!BARE_NEGATIONS.includes(tokens[i])) continue;
    let j = i + 1;
    let skips = 0;
    while (j < tokens.length && EXCLUSION_FILLERS.has(tokens[j]) && skips < MAX_FILLER_SKIP) {
      j++;
      skips++;
    }
    // Suppress just that one target token; if it's a topic cue it drops, and if
    // it's a verb (outcome negation) it's a no-op because verbs aren't cues.
    if (j < tokens.length) excluded.add(j);
  }

  return excluded;
}

/** Round to two decimals. */
function round2(n: number): number {
  return Math.round(n * 100) / 100;
}

/**
 * Classify a free-form question into life-area intents.
 *
 * Deterministic and offline. Returns a `primary` area (always defined — falls
 * back to `general`), a confidence in that primary, and every relevant area
 * ordered most-relevant first. `multiTopic` flags questions that legitimately
 * span areas; `excluded` lists topics the user steered away from.
 */
export function classifyIntent(question: string): IntentResult {
  const normalized = normalize(question);
  const tokens = normalized.length > 0 ? normalized.split(' ') : [];
  const singulars = tokens.map(singular);
  const excludedIdx = excludedIndices(tokens, singulars);

  const scores = new Map<LifeArea, { score: number; matched: string[] }>();
  const excludedAreas = new Set<LifeArea>();

  const consider = (area: LifeArea, cue: string, weight: number) => {
    const idx = findCueIndex(tokens, singulars, cue);
    if (idx === -1) return;
    if (excludedIdx.has(idx)) {
      excludedAreas.add(area);
      return; // suppressed by an exclusion marker
    }
    const entry = scores.get(area) ?? { score: 0, matched: [] };
    entry.score += weight;
    entry.matched.push(cue);
    scores.set(area, entry);
  };

  for (const area of Object.keys(AREA_CUES) as LifeArea[]) {
    const cues = AREA_CUES[area];
    for (const cue of cues.strong) consider(area, cue, STRONG_WEIGHT);
    for (const cue of cues.weak) consider(area, cue, WEAK_WEIGHT);
  }

  // No signal at all → honest general fallback.
  if (scores.size === 0) {
    return {
      primary: 'general',
      confidence: 0.2,
      areas: [{ area: 'general', score: 0, matched: [] }],
      multiTopic: false,
      usedFallback: true,
      excluded: [...excludedAreas].filter((a) => !scores.has(a)),
      normalized,
    };
  }

  const ranked: IntentMatch[] = [...scores.entries()]
    .map(([area, v]) => ({ area, score: v.score, matched: v.matched }))
    .sort((a, b) => b.score - a.score || a.area.localeCompare(b.area));

  const primaryScore = ranked[0].score;
  const totalScore = ranked.reduce((s, r) => s + r.score, 0);

  // Keep areas that are at least half as strong as the leader (and non-trivial).
  const keepThreshold = Math.max(primaryScore * 0.5, WEAK_WEIGHT);
  const kept = ranked.filter((r) => r.score >= keepThreshold);

  // Confidence: share of the evidence held by the primary, damped when the
  // total evidence is thin (a single weak cue shouldn't read as certainty).
  const share = primaryScore / totalScore;
  const evidence = Math.min(1, primaryScore / STRONG_WEIGHT);
  const confidence = round2(share * (0.55 + 0.45 * evidence));

  return {
    primary: ranked[0].area,
    confidence,
    areas: kept,
    multiTopic: kept.length >= 2,
    usedFallback: false,
    excluded: [...excludedAreas].filter((a) => !scores.has(a)),
    normalized,
  };
}

/** Convenience: just the single best area for a question. */
export function classifyPrimaryArea(question: string): LifeArea {
  return classifyIntent(question).primary;
}
