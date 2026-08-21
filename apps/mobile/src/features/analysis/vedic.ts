/**
 * Classical Vedic domain constants used to *interpret* a chart the deterministic
 * engine already computed. Nothing here is fabricated astronomy: sign
 * rulerships, the natural significators (kārakas), and house significations are
 * definitional in classical Jyotiṣa and identical across the standard texts.
 * The engine owns every position, dignity and strength; this module only
 * supplies the fixed interpretive vocabulary that turns those numbers into
 * plain-language classical meaning.
 *
 * This generalizes the original career-only reading helpers to every
 * life area: it adds the full 12-house significations, the primary houses of
 * each life area, and the natural kārakas of each area.
 */
import type { LifeArea } from './types';

/** Lowercase graha ids as the engine emits them. */
export type Graha =
  | 'sun'
  | 'moon'
  | 'mars'
  | 'mercury'
  | 'jupiter'
  | 'venus'
  | 'saturn'
  | 'rahu'
  | 'ketu';

/** Display names for grahas (engine also provides `display`; this is a fallback). */
export const GRAHA_NAME: Record<string, string> = {
  sun: 'the Sun',
  moon: 'the Moon',
  mars: 'Mars',
  mercury: 'Mercury',
  jupiter: 'Jupiter',
  venus: 'Venus',
  saturn: 'Saturn',
  rahu: 'Rahu',
  ketu: 'Ketu',
};

/** Bare (no article) display name, for sentence-initial or list use. */
export const GRAHA_BARE: Record<string, string> = {
  sun: 'Sun',
  moon: 'Moon',
  mars: 'Mars',
  mercury: 'Mercury',
  jupiter: 'Jupiter',
  venus: 'Venus',
  saturn: 'Saturn',
  rahu: 'Rahu',
  ketu: 'Ketu',
};

/** Sign number (1–12) → English name. */
export const SIGN_NAME: Record<number, string> = {
  1: 'Aries',
  2: 'Taurus',
  3: 'Gemini',
  4: 'Cancer',
  5: 'Leo',
  6: 'Virgo',
  7: 'Libra',
  8: 'Scorpio',
  9: 'Sagittarius',
  10: 'Capricorn',
  11: 'Aquarius',
  12: 'Pisces',
};

/**
 * Sign number (1–12) → ruling graha (the classical rulership table). House cusps
 * carry only a `sign_number`, so this is how the lord of a house is resolved.
 */
export const SIGN_LORD: Record<number, Graha> = {
  1: 'mars',
  2: 'venus',
  3: 'mercury',
  4: 'moon',
  5: 'sun',
  6: 'mercury',
  7: 'venus',
  8: 'mars',
  9: 'jupiter',
  10: 'saturn',
  11: 'saturn',
  12: 'jupiter',
};

/** Ordinal word for a house number, e.g. 10 → "10th". */
export function houseOrdinal(house: number): string {
  const words: Record<number, string> = {
    1: '1st',
    2: '2nd',
    3: '3rd',
    4: '4th',
    5: '5th',
    6: '6th',
    7: '7th',
    8: '8th',
    9: '9th',
    10: '10th',
    11: '11th',
    12: '12th',
  };
  return words[house] ?? `${house}th`;
}

/**
 * General classical significations of the twelve bhāvas (houses), phrased as a
 * short "the house of …" clause. These are the standard meanings shared by the
 * classical texts and are used to explain, in plain words, why any placement
 * matters — for every life area, not just career.
 */
export const HOUSE_MEANING: Record<number, string> = {
  1: 'the self, body, and overall direction of life',
  2: 'wealth, family, speech, and accumulated resources',
  3: 'courage, initiative, effort, siblings, and communication',
  4: 'mother, home, land, vehicles, and inner contentment',
  5: 'intelligence, children, creativity, and past merit',
  6: 'service, employment, daily work, health, debts, and competition',
  7: 'marriage, partnership, and open dealings with others',
  8: 'longevity, upheaval, inheritance, and the hidden or occult',
  9: 'fortune, dharma, higher learning, the guru, and the father',
  10: 'profession, status, and public action (the karma bhāva)',
  11: 'gains, income, networks, and the fulfilment of desires',
  12: 'loss, expenditure, foreign lands, seclusion, and liberation',
};

/** Ascendant-relative label for a house, used when a house has no other gloss. */
export function houseMeaning(house: number | undefined): string | undefined {
  if (house === undefined) return undefined;
  return HOUSE_MEANING[house];
}

/**
 * Broad fields of endeavour each graha classically favours, for flavour when a
 * significator's field of expression is relevant (chiefly career/business).
 */
export const GRAHA_FIELD: Record<string, string> = {
  sun: 'government, administration, leadership, medicine',
  moon: 'public-facing work, care, hospitality, fluids and travel',
  mars: 'engineering, defence, surgery, land, sport',
  mercury: 'commerce, writing, accounting, analysis, IT',
  jupiter: 'teaching, advisory, law, finance, counsel',
  venus: 'arts, design, luxury, relationships, entertainment',
  saturn: 'service, labour, structures, mining, long-term institutions',
  rahu: 'unconventional and foreign fields, technology, speculation',
  ketu: 'research, spirituality, niche technical craft',
};

/**
 * Short natural-significator (kāraka) descriptions per graha, so any area can
 * name why a graha matters to it. These are the classical kāraka roles.
 */
export const GRAHA_KARAKA_ROLE: Record<string, string> = {
  sun: 'the soul, vitality, authority, and the father',
  moon: 'the mind, emotions, and the mother',
  mars: 'energy, courage, siblings, land, and drive',
  mercury: 'intellect, speech, commerce, and learning',
  jupiter: 'wisdom, fortune, wealth, children, and the guru',
  venus: 'love, marriage, comfort, and the arts',
  saturn: 'discipline, service, labour, longevity, and steady effort',
  rahu: 'worldly desire, the foreign and unconventional',
  ketu: 'detachment, liberation, and the mystical',
};

/**
 * Primary houses (bhāvas) of each life area, in classical priority order. An
 * analyzer reads these houses, their lords, and their occupants. The first entry
 * is the area's principal house.
 */
export const AREA_HOUSES: Record<LifeArea, number[]> = {
  career: [10, 6, 2, 11],
  finance: [2, 11, 9, 5],
  relationship: [7, 5, 2],
  education: [4, 5, 2, 9],
  family: [2, 4, 3, 9],
  children: [5, 9, 11],
  health: [1, 6, 8],
  travel: [3, 9, 12],
  business: [7, 10, 3, 11],
  spirituality: [9, 12, 5, 8],
  personality: [1],
  life_purpose: [10, 9, 1],
  timing: [],
  general: [1, 10, 7, 4],
};

/**
 * Natural significators (kārakas) of each life area, in priority order. These
 * are the standard classical assignments (e.g. Jupiter as the kāraka of
 * children and wealth, Venus of marriage, Mercury of commerce and learning,
 * Saturn of work and longevity, Sun of the soul and vitality).
 */
export const AREA_KARAKAS: Record<LifeArea, Graha[]> = {
  career: ['saturn', 'sun', 'mercury'],
  finance: ['jupiter', 'venus', 'mercury'],
  relationship: ['venus', 'jupiter'],
  education: ['mercury', 'jupiter'],
  family: ['jupiter', 'moon', 'venus'],
  children: ['jupiter'],
  health: ['sun', 'saturn', 'moon'],
  travel: ['moon', 'rahu'],
  business: ['mercury', 'saturn'],
  spirituality: ['jupiter', 'ketu', 'saturn'],
  personality: ['moon', 'sun'],
  life_purpose: ['sun', 'saturn', 'jupiter'],
  timing: [],
  general: ['sun', 'moon'],
};

/**
 * Short noun for each area, used in timing roles ("a natural significator of
 * marriage") and activation phrasing. Kept terse on purpose.
 */
export const AREA_NOUN: Record<LifeArea, string> = {
  career: 'career',
  finance: 'wealth',
  relationship: 'marriage',
  education: 'education',
  family: 'family',
  children: 'children',
  health: 'health',
  travel: 'travel',
  business: 'business',
  spirituality: 'spirituality',
  personality: 'temperament',
  life_purpose: 'life direction',
  timing: 'developments',
  general: 'life',
};

/** Human-facing titles for each area (card headings, answer headlines). */
export const AREA_TITLE: Record<LifeArea, string> = {
  career: 'Career & work',
  finance: 'Wealth & finance',
  relationship: 'Love & marriage',
  education: 'Education & learning',
  family: 'Family & home',
  children: 'Children',
  health: 'Health & vitality',
  travel: 'Travel & relocation',
  business: 'Business & enterprise',
  spirituality: 'Spirituality & dharma',
  personality: 'Personality & self',
  life_purpose: 'Life purpose',
  timing: 'Timing & periods',
  general: 'Your chart overall',
};

/**
 * Short subject phrase used in the timing block, e.g. "the timing of
 * professional change is read from …". Keeps each area's "when" language natural.
 */
export const AREA_TIMING_SUBJECT: Record<LifeArea, string> = {
  career: 'professional change',
  finance: 'financial gain and expense',
  relationship: 'marriage and relationship',
  education: 'study and academic milestones',
  family: 'family developments',
  children: 'matters of children',
  health: 'shifts in health and vitality',
  travel: 'travel and relocation',
  business: 'business ventures',
  spirituality: 'spiritual turning points',
  personality: 'personal growth',
  life_purpose: 'unfolding life direction',
  timing: 'developments',
  general: 'life developments',
};

/**
 * A one-line description of what shapes each area, used as the reading's intro.
 */
export const AREA_INTRO: Record<LifeArea, string> = {
  career:
    'A classical reading of work and its timing — the significators in your chart and the periods that activate them.',
  finance:
    'What your chart says about wealth, income, and expenditure — the houses and significators of money, and when they are activated.',
  relationship:
    'What your chart says about love, marriage, and partnership — the 7th house, its lord, Venus, and the periods that bring them forward.',
  education:
    'What your chart says about learning and study — the houses of intelligence and schooling, Mercury and Jupiter, and their timing.',
  family:
    'What your chart says about family and home — the 2nd and 4th houses, their lords, and the significators of kin.',
  children:
    'What your chart says about children — the 5th house (progeny), Jupiter as its kāraka, and the periods that activate them.',
  health:
    'What your chart says about health and vitality — the 1st, 6th and 8th houses, the ascendant lord, and the significators of the body.',
  travel:
    'What your chart says about travel and relocation — the 3rd, 9th and 12th houses and their significators.',
  business:
    'What your chart says about business and enterprise — the 7th house of dealings, the 10th of profession, and their significators.',
  spirituality:
    'What your chart says about spirituality and dharma — the 9th, 12th and 5th houses, Jupiter and Ketu, and their timing.',
  personality:
    'What your chart says about temperament and self — the ascendant and its lord, the Moon (mind), and the Sun (soul).',
  life_purpose:
    'What your chart points to as life direction — the karma and dharma houses, the ascendant, and the Sun as the soul.',
  timing:
    'The classical timing of your life from the Vimśottarī daśā — the period you are running now and the ones ahead.',
  general:
    'A classical overview of your chart — the ascendant, the luminaries, and the period you are currently running.',
};

/** Dignity string (from the engine's dignities section) → plain-language gloss. */
export const DIGNITY_GLOSS: Record<string, string> = {
  exalted: 'exalted — very strong',
  moolatrikona: 'in moolatrikona — strong',
  own_sign: 'in its own sign — strong',
  friendly_sign: 'in a friendly sign — comfortable',
  neutral_sign: 'in a neutral sign',
  inimical_sign: 'in a difficult sign — under strain',
  debilitated: 'debilitated — weak',
};

/** True when a dignity marks classical strength (used to phrase supportively). */
export function isStrongDignity(dignity: string | undefined): boolean {
  return dignity === 'exalted' || dignity === 'moolatrikona' || dignity === 'own_sign';
}

/** True when a dignity marks classical weakness. */
export function isWeakDignity(dignity: string | undefined): boolean {
  return dignity === 'debilitated' || dignity === 'inimical_sign';
}
