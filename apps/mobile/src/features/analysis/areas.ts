/**
 * Life-area analyzers. Each turns the shared {@link ChartFacts} into a grounded
 * {@link AreaReading} for one area, using only engine values and fixed classical
 * rules. Eleven house-based areas share one generic analyzer (principal house →
 * its lord → occupants → natural kārakas → daśā timing → gochara); personality,
 * the whole-chart overview, and pure timing get purpose-built analyzers.
 *
 * Nothing here computes astronomy or predicts events. House lords are a fixed
 * rulership lookup; every claim traces to an engine value; absent data becomes an
 * honest "missing" note, never an invention.
 */
import type { PlanetRow } from '@/features/report/readers';
import type { AreaReading, LifeArea } from './types';
import type { ChartFacts } from './facts';
import { buildAreaTiming, findActiveLord } from './timing';
import { buildGocharaTransits } from './transits';
import { CAVEAT, dignityClause, joinList, placement } from './prose';
import {
  AREA_HOUSES,
  AREA_INTRO,
  AREA_KARAKAS,
  AREA_NOUN,
  AREA_TIMING_SUBJECT,
  AREA_TITLE,
  GRAHA_BARE,
  GRAHA_KARAKA_ROLE,
  HOUSE_MEANING,
  SIGN_NAME,
  houseOrdinal,
  type Graha,
} from './vedic';

/** The honest "nothing to read" result when the chart has no houses or planets. */
function emptyReading(area: LifeArea): AreaReading {
  return {
    area,
    title: AREA_TITLE[area],
    available: false,
    intro:
      `A ${AREA_TITLE[area].toLowerCase()} reading needs the chart’s houses and planetary ` +
      'positions, which aren’t present in this report.',
    significators: [],
    timing: [],
    transits: [],
    missing: ['This report doesn’t include the chart data a reading is built from.'],
    caveat: CAVEAT,
  };
}

/** Apply the shared gochara block to a reading in progress. */
function withTransits(facts: ChartFacts): { intro?: string; lines: string[] } {
  return buildGocharaTransits(facts);
}

/**
 * Generic analyzer for the house-based areas. Describes the area's principal
 * house fully (sign, lord, lord's placement, occupants), notes occupants of the
 * secondary houses, describes the natural kārakas, then builds daśā timing over
 * every activating graha and appends gochara.
 */
function analyzeGenericArea(area: LifeArea, facts: ChartFacts, now: Date): AreaReading {
  if (!facts.hasChart) return emptyReading(area);

  const houses = AREA_HOUSES[area];
  const areaNoun = AREA_NOUN[area];
  const significators: string[] = [];
  const missing: string[] = [];
  const described = new Set<string>(); // grahas whose placement we've already stated

  // Maps for the timing role describer.
  const houseLordOf = new Map<string, number>();
  const occupantHouseOf = new Map<string, number>();

  const describePlacement = (graha: string, sentence: string) => {
    significators.push(sentence);
    described.add(graha);
  };

  houses.forEach((house, index) => {
    const principal = index === 0;
    const hf = facts.houses.get(house);
    const ord = houseOrdinal(house);
    const meaning = HOUSE_MEANING[house];

    if (!hf || hf.signNumber === undefined) {
      if (principal) {
        missing.push(`The ${ord}-house sign isn’t available, so its lord can’t be resolved.`);
      }
    } else {
      const signName = SIGN_NAME[hf.signNumber];
      const lord = hf.lord;
      if (principal) {
        significators.push(
          `Your ${ord} house${meaning ? ` — ${meaning} —` : ''} falls in ${signName}` +
            `${lord ? `, ruled by ${GRAHA_BARE[lord]}` : ''}.`,
        );
      }
      // Describe the lord's placement — for the principal house always, and for
      // a secondary house only if that lord hasn't been described yet.
      if (lord) {
        if (!houseLordOf.has(lord)) houseLordOf.set(lord, house);
        const lordRow = facts.byId.get(lord);
        if (lordRow && (principal || !described.has(lord))) {
          const place = placement(lordRow);
          describePlacement(
            lord,
            `${GRAHA_BARE[lord]}, lord of your ${ord} house, ` +
              `${place ? `sits ${place}` : 'is present in the chart'}` +
              `${dignityClause(lord, facts.dignities)}.`,
          );
        }
      }
    }

    // Occupants of this area house (record for timing; describe once).
    if (hf) {
      for (const occ of hf.occupants) {
        const id = (occ.bodyId ?? occ.name).toLowerCase();
        if (!occupantHouseOf.has(id)) occupantHouseOf.set(id, house);
      }
      if (hf.occupants.length > 0) {
        const names = hf.occupants.map((p) => p.name);
        significators.push(
          `${joinList(names)} ${hf.occupants.length === 1 ? 'occupies' : 'occupy'} your ${ord} house` +
            `${meaning ? `, the house of ${meaning}` : ''}.`,
        );
      }
    }
  });

  // Natural kārakas of the area.
  const karakaSet = new Set<string>(AREA_KARAKAS[area]);
  for (const k of AREA_KARAKAS[area]) {
    const row = facts.byId.get(k);
    const role = GRAHA_KARAKA_ROLE[k];
    if (!row) {
      // Only flag the primary kāraka as missing to avoid noise.
      if (k === AREA_KARAKAS[area][0]) {
        missing.push(`${GRAHA_BARE[k]}, the natural significator of ${areaNoun}, isn’t available.`);
      }
      continue;
    }
    if (described.has(k)) {
      significators.push(`${GRAHA_BARE[k]} is also the natural significator of ${areaNoun}.`);
      continue;
    }
    const place = placement(row);
    describePlacement(
      k,
      `${GRAHA_BARE[k]}${role ? ` — ${role} —` : ''} ` +
        `${place ? `lies ${place}` : 'is present in the chart'}${dignityClause(k, facts.dignities)}.`,
    );
  }

  // Timing over every activating graha.
  const lords = new Set<string>([
    ...houseLordOf.keys(),
    ...occupantHouseOf.keys(),
    ...karakaSet,
  ]);
  const roleOf = (lord: string): string => {
    if (houseLordOf.has(lord)) return `as lord of your ${houseOrdinal(houseLordOf.get(lord)!)} house`;
    if (occupantHouseOf.has(lord)) {
      return `as a planet placed in your ${houseOrdinal(occupantHouseOf.get(lord)!)} house`;
    }
    if (karakaSet.has(lord)) return `as a natural significator of ${areaNoun}`;
    return `as a significator of ${areaNoun}`;
  };
  const timing = buildAreaTiming(facts, now, lords, roleOf, AREA_TIMING_SUBJECT[area]);
  if (timing.missing) missing.push(timing.missing);

  const transits = withTransits(facts);

  return {
    area,
    title: AREA_TITLE[area],
    available: true,
    intro: AREA_INTRO[area],
    significators,
    timingIntro: timing.intro,
    timing: timing.lines,
    transitsIntro: transits.intro,
    transits: transits.lines,
    missing,
    caveat: CAVEAT,
  };
}

/** Personality: the ascendant and its lord, the Moon (mind), and the Sun (soul). */
function analyzePersonality(facts: ChartFacts, now: Date): AreaReading {
  const area: LifeArea = 'personality';
  if (!facts.hasChart) return emptyReading(area);

  const significators: string[] = [];
  const missing: string[] = [];
  const lords = new Set<string>();

  const ascSign = facts.ascendantSignNumber;
  let lagnaLord: Graha | undefined;
  if (ascSign) {
    const signName = SIGN_NAME[ascSign];
    lagnaLord = facts.houses.get(1)?.lord ?? undefined;
    const nak = facts.ascendant.nakshatra.name;
    significators.push(
      `Your ascendant (lagna) rises in ${signName}${lagnaLord ? `, ruled by ${GRAHA_BARE[lagnaLord]}` : ''}` +
        `${nak ? `, in the nakshatra ${nak}` : ''} — this sets the tone of body, temperament, and outlook.`,
    );
    if (lagnaLord) {
      lords.add(lagnaLord);
      const row = facts.byId.get(lagnaLord);
      if (row) {
        const place = placement(row);
        significators.push(
          `${GRAHA_BARE[lagnaLord]}, lord of your ascendant, ` +
            `${place ? `sits ${place}` : 'is present in the chart'}${dignityClause(lagnaLord, facts.dignities)}` +
            ' — a principal shaper of how you meet the world.',
        );
      }
    }
  } else {
    missing.push('The ascendant sign isn’t available, so the lagna and its lord can’t be described.');
  }

  const moon = facts.byId.get('moon');
  if (moon) {
    lords.add('moon');
    const place = placement(moon);
    significators.push(
      `The Moon — the mind and emotions (manas) — ${place ? `lies ${place}` : 'is present in the chart'}` +
        `${dignityClause('moon', facts.dignities)}.`,
    );
  } else {
    missing.push('The Moon’s position isn’t available, so the emotional nature can’t be described.');
  }

  const sun = facts.byId.get('sun');
  if (sun) {
    lords.add('sun');
    const place = placement(sun);
    significators.push(
      `The Sun — the soul and vitality (ātma) — ${place ? `lies ${place}` : 'is present in the chart'}` +
        `${dignityClause('sun', facts.dignities)}.`,
    );
  }

  const roleOf = (lord: string): string => {
    if (lagnaLord && lord === lagnaLord) return 'as lord of your ascendant';
    if (lord === 'moon') return 'as the significator of the mind';
    if (lord === 'sun') return 'as the significator of the soul';
    return 'as a significator of temperament';
  };
  const timing = buildAreaTiming(facts, now, lords, roleOf, AREA_TIMING_SUBJECT[area]);
  if (timing.missing) missing.push(timing.missing);
  const transits = withTransits(facts);

  return {
    area,
    title: AREA_TITLE[area],
    available: true,
    intro: AREA_INTRO[area],
    significators,
    timingIntro: timing.intro,
    timing: timing.lines,
    transitsIntro: transits.intro,
    transits: transits.lines,
    missing,
    caveat: CAVEAT,
  };
}

/** Whole-chart overview: ascendant, luminaries, current period, and next windows. */
function analyzeGeneral(facts: ChartFacts, now: Date): AreaReading {
  const area: LifeArea = 'general';
  if (!facts.hasChart) return emptyReading(area);

  const significators: string[] = [];
  const missing: string[] = [];

  const ascSign = facts.ascendantSignNumber;
  const lagnaLord = facts.houses.get(1)?.lord ?? undefined;
  if (ascSign) {
    significators.push(
      `Your ascendant rises in ${SIGN_NAME[ascSign]}${lagnaLord ? `, ruled by ${GRAHA_BARE[lagnaLord]}` : ''} — ` +
        'the lens through which the whole chart is read.',
    );
  } else {
    missing.push('The ascendant sign isn’t available.');
  }

  const moon = facts.byId.get('moon');
  if (moon) {
    const sign = moon.sign.name ?? (moon.sign.number ? SIGN_NAME[moon.sign.number] : undefined);
    significators.push(
      `The Moon${sign ? ` is in ${sign}` : ' is placed'}${
        moon.house !== undefined ? `, in your ${houseOrdinal(moon.house)} house` : ''
      } — your emotional and instinctive nature.`,
    );
  }
  const sun = facts.byId.get('sun');
  if (sun) {
    const sign = sun.sign.name ?? (sun.sign.number ? SIGN_NAME[sun.sign.number] : undefined);
    significators.push(
      `The Sun${sign ? ` is in ${sign}` : ' is placed'}${
        sun.house !== undefined ? `, in your ${houseOrdinal(sun.house)} house` : ''
      } — your core drive and sense of self.`,
    );
  }

  // Timing over ALL grahas, so the block lists the current period and the next
  // few mahādaśās regardless of lord.
  const allLords = new Set<string>([
    'sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu', 'ketu',
  ]);
  const timing = buildAreaTiming(
    facts,
    now,
    allLords,
    () => 'as the ruler of that period',
    AREA_TIMING_SUBJECT[area],
  );
  if (timing.missing) missing.push(timing.missing);
  const transits = withTransits(facts);

  return {
    area,
    title: AREA_TITLE[area],
    available: true,
    intro: AREA_INTRO[area],
    significators,
    timingIntro: timing.intro,
    timing: timing.lines,
    transitsIntro: transits.intro,
    transits: transits.lines,
    missing,
    caveat: CAVEAT,
  };
}

/** Pure timing: the running period, what its lord rules, and the road ahead. */
function analyzeTiming(facts: ChartFacts, now: Date): AreaReading {
  const area: LifeArea = 'timing';
  if (!facts.hasChart) return emptyReading(area);

  const significators: string[] = [];
  const missing: string[] = [];

  const active = findActiveLord(facts, now);
  if (active.maha) {
    const lord = active.maha;
    const row = facts.byId.get(lord);
    const ruled = rulershipNote(facts, lord);
    const place = row ? placement(row) : '';
    significators.push(
      `You are running the ${GRAHA_BARE[lord] ?? lord} mahādaśā. ` +
        `${GRAHA_BARE[lord] ?? lord} ${place ? `lies ${place}` : 'is placed in your chart'}` +
        `${dignityClause(lord, facts.dignities)}${ruled ? ` and ${ruled}` : ''} — ` +
        'so its themes colour this whole period.',
    );
    if (active.antar && active.antar !== lord) {
      const aRuled = rulershipNote(facts, active.antar);
      significators.push(
        `Within it runs the ${GRAHA_BARE[active.antar] ?? active.antar} antardaśā` +
          `${aRuled ? `, which ${aRuled}` : ''} — the nearer-term flavour inside the larger period.`,
      );
    }
  } else if (facts.mahadashas.length === 0) {
    missing.push('This report doesn’t include a Vimśottarī daśā timeline.');
  }

  const allLords = new Set<string>([
    'sun', 'moon', 'mars', 'mercury', 'jupiter', 'venus', 'saturn', 'rahu', 'ketu',
  ]);
  const timing = buildAreaTiming(
    facts,
    now,
    allLords,
    () => 'as the ruler of that period',
    AREA_TIMING_SUBJECT[area],
  );
  if (timing.missing && facts.mahadashas.length > 0) missing.push(timing.missing);
  const transits = withTransits(facts);

  return {
    area,
    title: AREA_TITLE[area],
    available: true,
    intro: AREA_INTRO[area],
    significators,
    timingIntro: timing.intro,
    timing: timing.lines,
    transitsIntro: transits.intro,
    transits: transits.lines,
    missing,
    caveat: CAVEAT,
  };
}

/** "rules your 4th and 11th houses" — from the fixed rulership of the chart. */
function rulershipNote(facts: ChartFacts, graha: string): string | undefined {
  const ruled: number[] = [];
  for (const [house, hf] of facts.houses) {
    if (hf.lord === graha) ruled.push(house);
  }
  ruled.sort((a, b) => a - b);
  if (ruled.length === 0) return undefined;
  const ords = ruled.map(houseOrdinal);
  return `rules your ${joinList(ords)} house${ruled.length > 1 ? 's' : ''}`;
}

/** Map from area to its analyzer. Areas not listed use the generic analyzer. */
export const SPECIAL_ANALYZERS: Partial<Record<LifeArea, (f: ChartFacts, now: Date) => AreaReading>> = {
  personality: analyzePersonality,
  general: analyzeGeneral,
  timing: analyzeTiming,
};

export { analyzeGenericArea };
