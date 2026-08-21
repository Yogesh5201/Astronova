/**
 * Ask Astrova home — the launcher for free-form questions about a chart.
 *
 * This is a starting point, not the thread itself: pick which saved chart to
 * ground answers on, type a question (or tap a suggested one), and it opens a
 * new conversation seeded with that question. Recent conversations are listed
 * below for quick return. Everything is on-device: creating and listing threads
 * touches only local storage, and the answers (in the thread) come from the
 * offline interpreter — no network is required for the core experience.
 */
import React, { useCallback, useMemo, useState } from 'react';
import { Alert, Pressable, StyleSheet, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import {
  Screen,
  Text,
  Button,
  Input,
  Card,
  ListRow,
  Divider,
  SignGlyph,
} from '@/components';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';
import { useCharts, useConversations } from '@/stores';
import { isoToDate } from '@/features/report';
import type { ChartSummary } from '@/models';

/** Suggested opening questions (spec §20). Each is answerable offline. */
const SUGGESTED_PROMPTS = [
  'Will I change my career?',
  'How is my love life?',
  'When is marriage likely?',
  'Should I start a business?',
  'What does my current dasha mean?',
];

function groundingSubtitle(c: ChartSummary): string {
  return [
    c.label,
    c.ascendantSign ? `Asc ${c.ascendantSign}` : null,
    c.moonSign ? `Moon ${c.moonSign}` : null,
  ]
    .filter(Boolean)
    .join('  ·  ');
}

export default function AskHome() {
  const theme = useTheme();
  const router = useRouter();
  const { summaries: charts, refresh: refreshCharts } = useCharts();
  const {
    summaries: conversations,
    refresh: refreshConversations,
    createConversation,
    deleteConversation,
  } = useConversations();

  const [selectedId, setSelectedId] = useState<string | undefined>(undefined);
  const [pickerOpen, setPickerOpen] = useState(false);
  const [draft, setDraft] = useState('');
  const [starting, setStarting] = useState(false);

  // Keep both lists fresh when returning to this tab.
  useFocusEffect(
    useCallback(() => {
      void refreshCharts();
      void refreshConversations();
    }, [refreshCharts, refreshConversations]),
  );

  // Default the grounding chart to the most recent unless the user picks another.
  const selectedChart = useMemo<ChartSummary | undefined>(
    () => charts.find((c) => c.id === selectedId) ?? charts[0],
    [charts, selectedId],
  );

  const startThread = useCallback(
    async (question: string) => {
      const q = question.trim();
      if (q.length === 0 || starting) return;
      setStarting(true);
      try {
        const conv = await createConversation({
          chartId: selectedChart?.id,
          profileId: selectedChart?.profileId,
        });
        setDraft('');
        setPickerOpen(false);
        router.push(`/ask/${conv.id}?seed=${encodeURIComponent(q)}`);
      } catch (e) {
        Alert.alert('Could not start', e instanceof Error ? e.message : 'Please try again.');
      } finally {
        setStarting(false);
      }
    },
    [createConversation, selectedChart, router, starting],
  );

  const confirmDelete = useCallback(
    (id: string, title: string) => {
      Alert.alert('Delete conversation', `Remove “${title}”? This can’t be undone.`, [
        { text: 'Cancel', style: 'cancel' },
        { text: 'Delete', style: 'destructive', onPress: () => void deleteConversation(id) },
      ]);
    },
    [deleteConversation],
  );

  return (
    <Screen scroll stars keyboardAvoiding>
      <View style={styles.header}>
        <Text variant="overline" color="accent">
          Astrova
        </Text>
        <Text variant="displayLg" style={styles.title}>
          Ask Astrova
        </Text>
        <Text variant="body" color="secondary" style={styles.subtitle}>
          Ask anything about your chart. Answers are read from your saved chart, offline.
        </Text>
      </View>

      {/* Grounding chart */}
      {charts.length === 0 ? (
        <Card style={styles.block}>
          <Text variant="overline" color="tertiary">
            Grounding
          </Text>
          <Text variant="body" color="secondary" style={styles.blockBody}>
            You have no saved charts yet, so answers stay general. Calculate a chart to get
            readings grounded in your own planets.
          </Text>
          <Button
            title="New chart"
            variant="secondary"
            onPress={() => router.push('/profile/new')}
            style={styles.blockAction}
          />
        </Card>
      ) : (
        <Card style={styles.block}>
          <Text variant="overline" color="tertiary" style={styles.blockLabel}>
            Answering about
          </Text>
          <ListRow
            title={selectedChart?.profileName ?? 'Select a chart'}
            subtitle={selectedChart ? groundingSubtitle(selectedChart) : undefined}
            left={<SignGlyph sign={selectedChart?.ascendantSign} size={22} ring />}
            right={
              charts.length > 1 ? (
                <Text variant="label" color="accent">
                  {pickerOpen ? 'Done' : 'Change'}
                </Text>
              ) : undefined
            }
            onPress={charts.length > 1 ? () => setPickerOpen((o) => !o) : undefined}
            showChevron={false}
            divider={false}
          />
          {pickerOpen && charts.length > 1 ? (
            <View style={styles.picker}>
              <Divider spacing="sm" />
              {charts.map((c) => (
                <ListRow
                  key={c.id}
                  title={c.profileName}
                  subtitle={groundingSubtitle(c)}
                  left={<SignGlyph sign={c.ascendantSign} size={18} ring />}
                  right={
                    c.id === selectedChart?.id ? (
                      <Text variant="label" color="accent">
                        ✓
                      </Text>
                    ) : undefined
                  }
                  onPress={() => {
                    setSelectedId(c.id);
                    setPickerOpen(false);
                  }}
                  showChevron={false}
                  divider={false}
                />
              ))}
            </View>
          ) : null}
        </Card>
      )}

      {/* Composer */}
      <View style={styles.block}>
        <Input
          value={draft}
          onChangeText={setDraft}
          placeholder="e.g. What does my career look like this year?"
          multiline
          inputStyle={styles.composerInput}
        />
        <Button
          title="Ask Astrova"
          onPress={() => void startThread(draft)}
          disabled={draft.trim().length === 0}
          loading={starting}
          fullWidth
          style={styles.askButton}
        />
      </View>

      {/* Suggested prompts */}
      <View style={styles.block}>
        <Text variant="overline" color="tertiary" style={styles.blockLabel}>
          Try asking
        </Text>
        <View style={styles.chips}>
          {SUGGESTED_PROMPTS.map((p) => (
            <Pressable
              key={p}
              onPress={() => void startThread(p)}
              disabled={starting}
              accessibilityRole="button"
              accessibilityLabel={p}
              style={({ pressed }) => [
                styles.chip,
                {
                  backgroundColor: pressed ? theme.colors.bg.pressed : theme.colors.bg.raised,
                  borderColor: withAlpha(theme.colors.accent.base, 0.3),
                  borderRadius: theme.radius.pill,
                  opacity: starting ? 0.6 : 1,
                },
              ]}
            >
              <Text variant="caption" color="secondary">
                {p}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>

      {/* Recent conversations */}
      {conversations.length > 0 ? (
        <View style={styles.block}>
          <Text variant="overline" color="tertiary" style={styles.blockLabel}>
            Recent
          </Text>
          {conversations.map((c) => (
            <Card key={c.id} style={styles.recent}>
              <ListRow
                title={c.title}
                subtitle={[isoToDate(c.updatedAt), c.lastMessagePreview]
                  .filter(Boolean)
                  .join('  ·  ')}
                onPress={() => router.push(`/ask/${c.id}`)}
                onLongPress={() => confirmDelete(c.id, c.title)}
                showChevron
                divider={false}
              />
            </Card>
          ))}
        </View>
      ) : null}
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { marginBottom: 20 },
  title: { marginTop: 4 },
  subtitle: { marginTop: 8 },
  block: { marginBottom: 20 },
  blockLabel: { marginBottom: 8 },
  blockBody: { marginTop: 8 },
  blockAction: { marginTop: 16, alignSelf: 'flex-start' },
  picker: { marginTop: 4 },
  composerInput: { minHeight: 72, maxHeight: 160, textAlignVertical: 'top' },
  askButton: { marginTop: 12 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4 },
  chip: { borderWidth: 1, paddingHorizontal: 14, paddingVertical: 8, margin: 4 },
  recent: { marginBottom: 10 },
});
