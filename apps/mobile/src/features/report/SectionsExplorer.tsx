/**
 * SectionsExplorer — the seven derived sections as a single-open accordion.
 *
 * This is the §16 "modular report, opened by section (NOT one enormous report)"
 * surface: every section is listed with its honest status badge, and the ones
 * the engine actually produced expand in place to reveal their detail (rendered
 * by ./SectionDetail). Unavailable sections show the engine's own reason and
 * absent ones say so — neither expands, and nothing is fabricated.
 *
 * It supersedes the flat SectionsOverview in ReportView but does not replace it:
 * SectionsOverview remains a valid at-a-glance map and is still exported.
 */
import React, { useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Card, Text, Badge, type BadgeTone } from '@/components';
import { useTheme } from '@/theme';
import type { AstrovaReport, DerivedSection } from '@/contract';
import { getSectionStatuses, type SectionStatus } from './sections';
import { SectionDetail } from './SectionDetail';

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

interface RowProps {
  report: AstrovaReport;
  status: SectionStatus;
  last: boolean;
  open: boolean;
  onToggle: (key: DerivedSection) => void;
}

function SectionRow({ report, status, last, open, onToggle }: RowProps) {
  const theme = useTheme();
  const badge = badgeFor(status);
  const expandable = status.state === 'included';
  const subtitle =
    status.state === 'unavailable' && status.reason ? status.reason : status.meta.blurb;

  const header = (
    <View style={styles.headerRow}>
      <View style={styles.disclosure}>
        {expandable ? (
          <Text variant="caption" color={open ? 'accent' : 'tertiary'}>
            {open ? '▾' : '▸'}
          </Text>
        ) : null}
      </View>
      <View style={styles.headerText}>
        <Text variant="bodyStrong">{status.meta.title}</Text>
        <Text variant="caption" color="secondary" style={styles.blurb}>
          {subtitle}
        </Text>
      </View>
      <Badge tone={badge.tone} label={badge.label} />
    </View>
  );

  return (
    <View
      style={[
        styles.row,
        {
          borderBottomWidth: last ? 0 : theme.borderWidth.hairline,
          borderBottomColor: theme.colors.border.default,
        },
      ]}
    >
      {expandable ? (
        <Pressable
          onPress={() => onToggle(status.meta.key)}
          accessibilityRole="button"
          accessibilityState={{ expanded: open }}
          accessibilityLabel={`${status.meta.title}, ${open ? 'collapse' : 'expand'}`}
          style={({ pressed }) => [
            styles.pressable,
            pressed ? { backgroundColor: theme.colors.bg.pressed } : null,
          ]}
        >
          {header}
        </Pressable>
      ) : (
        <View style={styles.pressable}>{header}</View>
      )}
      {expandable && open ? (
        <View
          style={[styles.detail, { borderTopColor: theme.colors.border.default, borderTopWidth: theme.borderWidth.hairline }]}
        >
          <SectionDetail report={report} section={status.meta.key} />
        </View>
      ) : null}
    </View>
  );
}

export function SectionsExplorer({ report }: { report: AstrovaReport }) {
  const statuses = getSectionStatuses(report);

  // Filter out absent and unavailable sections to clean up the UI
  const visibleStatuses = statuses.filter(s => s.state === 'included');

  if (visibleStatuses.length === 0) return null;

  // Single-open accordion: keeps the report modular rather than one long dump.
  const [openKey, setOpenKey] = useState<DerivedSection | null>(null);
  const onToggle = (key: DerivedSection) =>
    setOpenKey((prev) => (prev === key ? null : key));

  const anyIncluded = statuses.some((s) => s.state === 'included');

  return (
    <View>
      <Text variant="overline" color="tertiary" style={styles.heading}>
        Sections
      </Text>
      <Card padded>
        {visibleStatuses.map((s, i) => (
          <SectionRow
            key={s.meta.key}
            report={report}
            status={s}
            last={i === statuses.length - 1}
            open={openKey === s.meta.key}
            onToggle={onToggle}
          />
        ))}
      </Card>
      {anyIncluded ? (
        <Text variant="caption" color="tertiary" style={styles.legend}>
          Tap an included section to open it.
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: 8 },
  row: {},
  pressable: { borderRadius: 8 },
  headerRow: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 12,
  },
  disclosure: { width: 18, alignItems: 'center', justifyContent: 'center' },
  headerText: { flex: 1, paddingRight: 12 },
  blurb: { marginTop: 2 },
  detail: { paddingTop: 12, paddingBottom: 14, paddingLeft: 18 },
  legend: { marginTop: 10, lineHeight: 16 },
});
