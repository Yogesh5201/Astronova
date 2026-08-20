/**
 * VerificationCard — the report's integrity surface, shown verbatim.
 *
 * Astrova's whole premise is that the engine is the source of truth and the app
 * never fabricates. Part of honoring that is being transparent about what has
 * NOT yet been independently cross-checked: the engine attaches a verification
 * block (a note, sections pending stage-1 cross-check, and deferred items), and
 * we surface it plainly rather than burying it. Structural validity is not the
 * same as astrological verification, and the UI says so.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Text, Badge } from '@/components';
import { useTheme } from '@/theme';
import type { AstrovaReport } from '@/contract';

function asRecord(v: unknown): Record<string, unknown> | null {
  return v && typeof v === 'object' && !Array.isArray(v) ? (v as Record<string, unknown>) : null;
}

function stringList(v: unknown): string[] {
  return Array.isArray(v) ? v.filter((x): x is string => typeof x === 'string') : [];
}

export function VerificationCard({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const verification = asRecord(report.verification);
  if (!verification) return null;

  const note = typeof verification.note === 'string' ? verification.note : undefined;
  const pending = stringList(verification.pending_stage1_crosscheck);
  const deferredCount = Array.isArray(verification.deferred) ? verification.deferred.length : 0;

  if (!note && pending.length === 0 && deferredCount === 0) return null;

  return (
    <View>
      <Text variant="overline" color="tertiary" style={styles.heading}>
        Verification
      </Text>
      <Card padded>
        {note ? (
          <Text variant="body" color="secondary">
            {note}
          </Text>
        ) : null}

        {pending.length > 0 ? (
          <View style={styles.block}>
            <Text variant="label" color="tertiary" style={styles.subLabel}>
              Pending independent cross-check
            </Text>
            <View style={styles.chips}>
              {pending.map((name) => (
                <Badge key={name} tone="warning" label={name} style={styles.chip} />
              ))}
            </View>
          </View>
        ) : null}

        {deferredCount > 0 ? (
          <Text variant="caption" color="tertiary" style={styles.block}>
            {deferredCount} item{deferredCount === 1 ? '' : 's'} deferred pending future verification.
          </Text>
        ) : null}

        <View
          style={[
            styles.footnote,
            {
              borderTopWidth: theme.borderWidth.hairline,
              borderTopColor: theme.colors.border.default,
              marginTop: theme.spacing.md,
              paddingTop: theme.spacing.md,
            },
          ]}
        >
          <Text variant="caption" color="tertiary">
            A structurally valid report is not the same as an astrologically verified one.
          </Text>
        </View>
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  heading: { marginBottom: 8 },
  block: { marginTop: 12 },
  subLabel: { marginBottom: 8 },
  chips: { flexDirection: 'row', flexWrap: 'wrap' },
  chip: { marginRight: 8, marginBottom: 8 },
  footnote: {},
});
