/**
 * SectionsOverview — an honest, at-a-glance map of the seven derived sections
 * and whether this report carries each. It deliberately shows unavailable and
 * absent sections too (not just the present ones): the app's contract is to
 * reflect exactly what the engine produced, including what it declined to
 * compute for this request.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Text, Badge, type BadgeTone } from '@/components';
import { useTheme } from '@/theme';
import type { AstrovaReport } from '@/contract';
import { getSectionStatuses, type SectionStatus } from './sections';

function badgeFor(status: SectionStatus): { tone: BadgeTone; label: string } {
  switch (status.state) {
    case 'included':
      return { tone: 'benefic', label: 'Included' };
    case 'unavailable':
      return { tone: 'warning', label: 'Unavailable' };
    case 'absent':
    default:
      return { tone: 'neutral', label: 'Not included' };
  }
}

function SectionLine({ status, last }: { status: SectionStatus; last: boolean }) {
  const theme = useTheme();
  const badge = badgeFor(status);
  return (
    <View
      style={[
        styles.row,
        {
          paddingVertical: theme.spacing.md,
          borderBottomWidth: last ? 0 : theme.borderWidth.hairline,
          borderBottomColor: theme.colors.border.default,
        },
      ]}
    >
      <View style={styles.rowText}>
        <Text variant="bodyStrong">{status.meta.title}</Text>
        <Text variant="caption" color="secondary" style={styles.blurb}>
          {status.state === 'unavailable' && status.reason
            ? status.reason
            : status.meta.blurb}
        </Text>
      </View>
      <Badge tone={badge.tone} label={badge.label} />
    </View>
  );
}

export function SectionsOverview({ report }: { report: AstrovaReport }) {
  const statuses = getSectionStatuses(report);
  return (
    <View>
      <Text variant="overline" color="tertiary" style={styles.heading}>
        Sections
      </Text>
      <Card padded>
        {statuses.map((s, i) => (
          <SectionLine key={s.meta.key} status={s} last={i === statuses.length - 1} />
        ))}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: 8 },
  row: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  rowText: { flex: 1, paddingRight: 12 },
  blurb: { marginTop: 2 },
});
