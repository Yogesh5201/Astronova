/**
 * AreaReadingCard — display-only renderer for one grounded life-area reading.
 *
 * It computes nothing. An analyzer in `@/features/analysis` does the (pure,
 * classical, offline) interpretation over the engine's own values and returns an
 * {@link AreaReading}; this component only lays that result out in the app's
 * visual language. Blocks with no content simply don't render — the reading never
 * pads itself with invented material, and it always closes with the honest caveat
 * that this is classical interpretation, not literal prediction.
 *
 * This generalizes the former career-only card to every life area with no change
 * in layout: the same intro → significators → timing → transits → missing →
 * caveat structure, driven by whichever area's reading it is handed.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Text } from '@/components';
import { useTheme } from '@/theme';
import type { AreaReading } from '@/features/analysis';

export interface AreaReadingCardProps {
  reading: AreaReading;
  /** Show the area title as an overline heading above the card. Default true. */
  showTitle?: boolean;
}

function Bullet({ children, marker = '✦' }: { children: string; marker?: string }) {
  return (
    <View style={styles.bulletRow}>
      <Text variant="body" color="accent" style={styles.bulletMark}>
        {marker}
      </Text>
      <Text variant="body" color="secondary" style={styles.flex}>
        {children}
      </Text>
    </View>
  );
}

function BlockLabel({ children }: { children: string }) {
  return (
    <Text variant="overline" color="accent" style={styles.blockLabel}>
      {children}
    </Text>
  );
}

export function AreaReadingCard({ reading, showTitle = true }: AreaReadingCardProps) {
  const theme = useTheme();

  return (
    <View>
      {showTitle ? (
        <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
          {reading.title}
        </Text>
      ) : null}
      <Card glow padded>
        <Text variant="body" color="secondary">
          {reading.intro}
        </Text>

        {reading.significators.length > 0 ? (
          <View style={styles.block}>
            <BlockLabel>What your chart shows</BlockLabel>
            {reading.significators.map((s, i) => (
              <Bullet key={`sig-${i}`}>{s}</Bullet>
            ))}
          </View>
        ) : null}

        {reading.timing.length > 0 ? (
          <View style={styles.block}>
            <BlockLabel>When · classical windows</BlockLabel>
            {reading.timingIntro ? (
              <Text variant="caption" color="tertiary" style={styles.blockIntro}>
                {reading.timingIntro}
              </Text>
            ) : null}
            {reading.timing.map((t, i) => (
              <Bullet key={`time-${i}`} marker="◆">
                {t}
              </Bullet>
            ))}
          </View>
        ) : null}

        {reading.transits.length > 0 ? (
          <View style={styles.block}>
            <BlockLabel>Current transits</BlockLabel>
            {reading.transitsIntro ? (
              <Text variant="caption" color="tertiary" style={styles.blockIntro}>
                {reading.transitsIntro}
              </Text>
            ) : null}
            {reading.transits.map((t, i) => (
              <Bullet key={`tr-${i}`} marker="◆">
                {t}
              </Bullet>
            ))}
          </View>
        ) : null}

        {reading.missing.length > 0 ? (
          <View style={styles.block}>
            {reading.missing.map((m, i) => (
              <Text key={`miss-${i}`} variant="caption" color="tertiary" style={styles.missing}>
                · {m}
              </Text>
            ))}
          </View>
        ) : null}

        <View style={[styles.caveat, { borderTopColor: theme.colors.border.default }]}>
          <Text variant="caption" color="tertiary">
            {reading.caveat}
          </Text>
        </View>
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  sectionHeading: { marginBottom: 8 },
  block: { marginTop: 16 },
  blockLabel: { marginBottom: 8 },
  blockIntro: { marginBottom: 8 },
  bulletRow: { flexDirection: 'row', alignItems: 'flex-start', paddingVertical: 6 },
  bulletMark: { marginRight: 10, marginTop: 1 },
  missing: { marginTop: 4 },
  caveat: { marginTop: 18, paddingTop: 14, borderTopWidth: StyleSheet.hairlineWidth },
});
