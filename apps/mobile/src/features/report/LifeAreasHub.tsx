/**
 * LifeAreasHub — a modular, offline life-area reader inside the report.
 *
 * Rather than one enormous scroll of every reading (spec §16), this surfaces the
 * full life-area framework (spec §8 — not career-only) as a row of tappable chips
 * with a single reading open at a time: a section you open, not a wall of text.
 * Every reading is produced by the offline analysis framework from the engine's
 * own values — the hub computes no astrology and never calls the network. Areas
 * the chart can't support (no houses and no planets) are simply not offered.
 */
import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Text } from '@/components';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';
import type { AstrovaReport } from '@/contract';
import { analyzeAllAreas, type AreaReading, type LifeArea } from '@/features/analysis';
import { AreaReadingCard } from './AreaReadingCard';

export interface LifeAreasHubProps {
  report: AstrovaReport;
}

export function LifeAreasHub({ report }: LifeAreasHubProps) {
  const theme = useTheme();

  // Every area, analyzed once over a single facts build (pure + deterministic).
  const readings = useMemo(() => analyzeAllAreas(report), [report]);
  const available = useMemo(() => readings.filter((r) => r.available), [readings]);

  const [activeArea, setActiveArea] = useState<LifeArea | null>(null);

  // Default to the first available area (career) without locking the user in.
  const active: AreaReading | undefined =
    available.find((r) => r.area === activeArea) ?? available[0];

  if (available.length === 0 || !active) return null;

  return (
    <View>
      <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
        Life areas
      </Text>
      <View style={styles.chips}>
        {available.map((r) => {
          const selected = r.area === active.area;
          return (
            <Pressable
              key={r.area}
              onPress={() => setActiveArea(r.area)}
              accessibilityRole="button"
              accessibilityState={{ selected }}
              accessibilityLabel={r.title}
              style={({ pressed }) => [
                styles.chip,
                {
                  borderRadius: theme.radius.pill,
                  borderColor: withAlpha(theme.colors.accent.base, selected ? 0.6 : 0.28),
                  backgroundColor: selected
                    ? withAlpha(theme.colors.accent.base, 0.16)
                    : pressed
                      ? theme.colors.bg.pressed
                      : theme.colors.bg.raised,
                },
              ]}
            >
              <Text variant="caption" color={selected ? 'accent' : 'secondary'}>
                {r.title}
              </Text>
            </Pressable>
          );
        })}
      </View>
      <AreaReadingCard reading={active} showTitle={false} />
    </View>
  );
}

const styles = StyleSheet.create({
  sectionHeading: { marginBottom: 10 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4, marginBottom: 14 },
  chip: { borderWidth: 1, paddingHorizontal: 14, paddingVertical: 8, margin: 4 },
});
