/**
 * AnswerView — display-only rendering of one grounded {@link AstrologyAnswer}.
 *
 * It only lays out what the interpreter produced: prose paragraphs, the grounded
 * supporting sections (significators / timing / transits), any honest "not in
 * this chart" notes, and the standing caveat. It never computes or asserts
 * astrology itself — the engine and its offline interpreter are the source of
 * truth. A small provenance line makes the offline, chart-grounded nature clear.
 */

import React, { useState } from 'react';
import { StyleSheet, View, Pressable } from 'react-native';

import { Text, Divider } from '@/components';
import { useTheme } from '@/theme';
import { AREA_TITLE } from '@/features/analysis';
import type { AstrologyAnswer } from '@/features/interpreter';

function Bullet({ children }: { children: string }) {
  const theme = useTheme();
  return (
    <View style={styles.bulletRow}>
      <Text variant="body" color="accent" style={styles.bulletDot}>
        ·
      </Text>
      <Text variant="body" color="secondary" style={styles.bulletText}>
        {children}
      </Text>
    </View>
  );
}

export interface AnswerViewProps {
  answer: AstrologyAnswer;
}


export function AnswerView({ answer }: AnswerViewProps) {
  const theme = useTheme();
  const hasNotes = answer.notes.length > 0;
  const [expanded, setExpanded] = useState(false);
  const hasSections = answer.sections.length > 0;


  return (
    <View>
      {/* Prose reply */}
      {answer.paragraphs.map((p, i) => (
        <Text
          key={`p${i}`}
          variant="body"
          color="secondary"
          style={i > 0 ? styles.paragraphGap : undefined}
        >
          {p}
        </Text>
      ))}

      {/* Grounded supporting detail (Read more) */}
      {hasSections ? (
        <View style={styles.sectionContainer}>
          <Pressable onPress={() => setExpanded(!expanded)} style={styles.expandButton}>
            <Text variant="bodyStrong" color="accent">
              {expanded ? 'Read less' : 'Read more (technical explanation)'}
            </Text>
          </Pressable>
          {expanded && (
            <View style={styles.expandedContent}>
              {answer.sections.map((section, si) => (
                <View key={`s${si}`} style={styles.section}>
                  <Text variant="overline" color="accent" style={styles.sectionHeading}>
                    {section.heading}
                  </Text>
                  {section.points.map((pt, pi) => (
                    <Bullet key={`s${si}p${pi}`}>{pt}</Bullet>
                  ))}
                </View>
              ))}
            </View>
          )}
        </View>
      ) : null}

      {/* Honest notes about absent chart data */}
      {hasNotes ? (
        <View style={styles.notes}>
          {answer.notes.map((n, ni) => (
            <Text key={`n${ni}`} variant="caption" color="tertiary" style={styles.noteLine}>
              {n}
            </Text>
          ))}
        </View>
      ) : null}

      {/* Caveat + provenance */}
      {answer.caveat.length > 0 || answer.grounded ? (
        <>
          <Divider spacing="md" />
          {answer.caveat.length > 0 ? (
            <Text variant="caption" color="tertiary">
              {answer.caveat}
            </Text>
          ) : null}
          <Text variant="caption" color="tertiary" style={styles.provenance}>
            {answer.grounded
              ? `Read from your chart · ${AREA_TITLE[answer.routing.primary]} · offline`
              : 'Offline · no chart calculated yet'}
          </Text>
        </>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  paragraphGap: { marginTop: 10 },
  section: { marginTop: 16 },
  sectionHeading: { marginBottom: 8 },
  bulletRow: { flexDirection: 'row', marginTop: 6 },
  bulletDot: { width: 14, textAlign: 'center' },
  bulletText: { flex: 1 },
  notes: { marginTop: 14 },
  noteLine: { marginTop: 4 },
  provenance: { marginTop: 6 },
  sectionContainer: { marginTop: 16 },
  expandButton: { paddingVertical: 8 },
  expandedContent: { marginTop: 8 },
});
