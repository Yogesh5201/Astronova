/**
 * Shared gochara (transit) composition. The slow transits of Jupiter and Saturn
 * are the ones classical gochara weighs most heavily, and their meaning is
 * broadly the same wherever they fall, so this block is area-neutral: analyzers
 * include it to add a "what's moving now" note. It renders ONLY if the report
 * carried the gochara section, and always names the reference frame (from the
 * Moon or the ascendant) so a "10th house from the Moon" is never misread as the
 * natal 10th.
 */
import type { ChartFacts } from './facts';
import { GRAHA_BARE, houseOrdinal } from './vedic';

export interface AreaTransits {
  intro?: string;
  lines: string[];
}

/** Build Jupiter/Saturn gochara notes, or an empty result if none are present. */
export function buildGocharaTransits(facts: ChartFacts): AreaTransits {
  const gochara = facts.gochara;
  if (!gochara) return { lines: [] };

  const frame =
    gochara.referenceKind === 'ascendant'
      ? 'from your ascendant'
      : gochara.referenceKind === 'moon'
        ? 'from your Moon'
        : '';
  const intro = `Classical gochara — where Jupiter and Saturn are transiting now${
    frame ? `, counted ${frame}` : ''
  }:`;

  const lines: string[] = [];
  const describe = (planet: 'saturn' | 'jupiter', note: string) => {
    const t = gochara.transits.get(planet);
    if (!t || t.house === undefined) return;
    const verdict =
      t.favorable === true
        ? ', which the engine marks favourable'
        : t.favorable === false
          ? ', which the engine marks challenging'
          : '';
    lines.push(
      `${GRAHA_BARE[planet]} is transiting the ${houseOrdinal(t.house)} house` +
        `${frame ? ` ${frame}` : ''}${verdict}. ${note}`,
    );
  };
  describe(
    'saturn',
    'Saturn’s transit classically brings pressure to consolidate, prove, and formalise wherever it falls — demanding but maturing.',
  );
  describe(
    'jupiter',
    'Jupiter’s transit classically opens growth and opportunity wherever it falls — traditionally most supportive over the 1st, 5th, 9th, 10th or 11th.',
  );

  return lines.length > 0 ? { intro, lines } : { lines: [] };
}
