/**
 * Starfield — the app's signature ambient layer: a scatter of faint stars over
 * the night-sky gradient. Positions are generated once from a fixed seed so the
 * field is stable across re-renders (no distracting reflow) yet looks organic.
 *
 * Purely decorative and non-interactive (`pointerEvents="none"`); it never
 * intercepts touches from the content above it.
 */
import React, { useMemo } from 'react';
import { StyleSheet, View, type ViewStyle } from 'react-native';
import { useTheme } from '@/theme';

type Density = 'low' | 'medium' | 'high';

const COUNT: Record<Density, number> = { low: 24, medium: 44, high: 72 };

/** Deterministic PRNG (mulberry32) so the field is identical every mount. */
function mulberry32(seed: number): () => number {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

interface Star {
  /** Percent of container height (0..100). */
  top: number;
  /** Percent of container width (0..100). */
  left: number;
  size: number;
  opacity: number;
  tier: 'bright' | 'mid' | 'faint';
}

function buildStars(count: number, seed: number): Star[] {
  const rand = mulberry32(seed);
  const stars: Star[] = [];
  for (let i = 0; i < count; i += 1) {
    const r = rand();
    const tier: Star['tier'] = r > 0.92 ? 'bright' : r > 0.6 ? 'mid' : 'faint';
    const size = tier === 'bright' ? 2.5 + rand() * 1.5 : 1 + rand() * 1.5;
    stars.push({
      top: Number((rand() * 100).toFixed(2)),
      left: Number((rand() * 100).toFixed(2)),
      size,
      opacity: tier === 'bright' ? 0.9 : tier === 'mid' ? 0.55 : 0.3,
      tier,
    });
  }
  return stars;
}

export interface StarfieldProps {
  density?: Density;
  /** Change to regenerate a different (still deterministic) arrangement. */
  seed?: number;
  style?: ViewStyle;
}

export function Starfield({ density = 'medium', seed = 7, style }: StarfieldProps) {
  const theme = useTheme();
  const stars = useMemo(() => buildStars(COUNT[density], seed), [density, seed]);
  const tierColor = {
    bright: theme.colors.star.bright,
    mid: theme.colors.star.mid,
    faint: theme.colors.star.faint,
  };

  return (
    <View pointerEvents="none" style={[StyleSheet.absoluteFill, style]}>
      {stars.map((s, i) => (
        <View
          key={i}
          style={{
            position: 'absolute',
            top: `${s.top}%`,
            left: `${s.left}%`,
            width: s.size,
            height: s.size,
            borderRadius: s.size / 2,
            backgroundColor: tierColor[s.tier],
            opacity: s.opacity,
          }}
        />
      ))}
    </View>
  );
}
