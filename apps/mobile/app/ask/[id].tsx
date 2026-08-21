/**
 * Ask Astrova thread — one conversation about a chart.
 *
 * Loads the persisted thread (and, if linked, the grounding chart's report) and
 * renders the turn-by-turn exchange. Each send:
 *   1. appends + persists the user's turn,
 *   2. asks the OFFLINE interpreter for a grounded answer over the chart,
 *   3. appends + persists the assistant's turn (the full answer, verbatim),
 *   4. advances a rolling ConversationContext so follow-ups stay on topic.
 *
 * The interpreter is authoritative and offline — it never calls the network and
 * never fabricates astrology; when no chart is linked it answers honestly that a
 * chart is needed. A conversation opened from the home is seeded once with the
 * question the user typed there. Reopening a saved thread rebuilds its context
 * from history, so continuity survives an app restart with no network.
 */
import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Alert, FlatList, StyleSheet, View } from 'react-native';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { Screen, Text, LoadingState, EmptyState, ErrorState } from '@/components';
import { useCharts, useConversations, usePreferences } from '@/stores';
import { AstrovaApiClient } from '@/api/client';
import { createInterpreter, type ConversationContext } from '@/features/interpreter';
import {
  MessageItem,
  FollowUps,
  Composer,
  buildContextFromHistory,
  nextContext,
} from '@/features/ask';
import type { AstrovaReport } from '@/contract';
import type { Message } from '@/models';

type LoadState =
  | { status: 'loading' }
  | { status: 'ready' }
  | { status: 'notfound' }
  | { status: 'error'; message: string };

function shortTitle(text: string): string {
  const flat = text.replace(/\s+/g, ' ').trim();
  return flat.length > 40 ? `${flat.slice(0, 39)}…` : flat;
}

export default function AskThreadScreen() {
  const router = useRouter();
  const { id, seed } = useLocalSearchParams<{ id: string; seed?: string }>();
  const { getConversation, appendMessage } = useConversations();
  const { effectiveApiBaseUrl } = usePreferences();
  const apiClient = useMemo(() => new AstrovaApiClient({ baseUrl: effectiveApiBaseUrl }), [effectiveApiBaseUrl]);
  const { getChart } = useCharts();

  // One offline interpreter for the life of the screen.
  const interpreter = useMemo(() => createInterpreter(), []);

  const [load, setLoad] = useState<LoadState>({ status: 'loading' });
  const [loadedTitle, setLoadedTitle] = useState('Ask Astrova');
  const [messages, setMessages] = useState<Message[]>([]);
  const [chart, setChart] = useState<AstrovaReport | null>(null);
  const [context, setContext] = useState<ConversationContext>({});
  const [draft, setDraft] = useState('');
  const [sending, setSending] = useState(false);

  const seededRef = useRef(false);
  const listRef = useRef<FlatList<Message>>(null);

  // Load the thread and its grounding chart once.
  useEffect(() => {
    let active = true;
    setLoad({ status: 'loading' });
    (async () => {
      try {
        const record = await getConversation(id);
        if (!active) return;
        if (!record) {
          setLoad({ status: 'notfound' });
          return;
        }
        let report: AstrovaReport | null = null;
        if (record.chartId) {
          const chartRecord = await getChart(record.chartId);
          if (!active) return;
          report = chartRecord?.report ?? null;
        }
        setChart(report);
        setMessages(record.messages);
        setContext(buildContextFromHistory(record.messages));
        setLoadedTitle(record.title);
        setLoad({ status: 'ready' });
      } catch (e) {
        if (!active) return;
        setLoad({
          status: 'error',
          message: e instanceof Error ? e.message : 'Could not open this conversation.',
        });
      }
    })();
    return () => {
      active = false;
    };
  }, [id, getConversation, getChart]);

  const send = useCallback(
    async (raw: string) => {
      const text = raw.trim();
      if (text.length === 0 || sending) return;
      setSending(true);
      setDraft('');
      try {
        // 1. Persist + show the user's turn.
        const userMsg = await appendMessage(id, { role: 'user', text });
        setMessages((prev) => [...prev, userMsg]);
        // 2. Grounded answer, computed offline over the chart.
        const now = new Date();
        let answer = await interpreter.answer(text, chart, { ...context, now });

        // 3. Ask Gemini for the smart, conversational answer!
        let aiText = answer.paragraphs[0] ?? 'Here is what your chart shows.';
        if (chart) {
          try {
            const history = messages.map((m) => ({ role: m.role, text: m.text }));
            const response = await apiClient.postAsk({
              structured_chart: chart,
              message: text,
              history: history
            });
            if (response && response.trim().length > 0) {
              aiText = response;
              answer = { ...answer, paragraphs: [aiText], source: 'cloud' as const };
            }
          } catch (err) {
            console.warn("AI fallback to local", err);
          }
        }

        // 4. Persist + show the assistant's turn (full answer kept verbatim).
        const assistantMsg = await appendMessage(id, {
          role: 'assistant',
          text: aiText,
          answer,
        });
        setMessages((prev) => [...prev, assistantMsg]);
        // 4. Advance rolling context for the next follow-up.
        setContext((prev) => nextContext(prev, answer, now));
      } catch (e) {
        Alert.alert('Something went wrong', e instanceof Error ? e.message : 'Please try again.');
      } finally {
        setSending(false);
      }
    },
    [id, sending, chart, context, interpreter, appendMessage, apiClient, messages],
  );

  // Auto-send the seed question exactly once, into an empty thread.
  useEffect(() => {
    if (load.status !== 'ready') return;
    if (seededRef.current) return;
    if (!seed || seed.trim().length === 0) return;
    if (messages.length > 0) return;
    seededRef.current = true;
    void send(seed);
  }, [load.status, seed, messages.length, send]);

  // Keep the newest turn in view.
  useEffect(() => {
    if (messages.length === 0) return;
    const t = setTimeout(() => listRef.current?.scrollToEnd({ animated: true }), 60);
    return () => clearTimeout(t);
  }, [messages.length, sending]);

  // Header title: the opening question if present, else the stored title.
  const headerTitle = useMemo(() => {
    const firstUser = messages.find((m) => m.role === 'user');
    return firstUser ? shortTitle(firstUser.text) : loadedTitle;
  }, [messages, loadedTitle]);

  // Follow-ups from the most recent grounded answer (only while idle).
  const followUps = useMemo(() => {
    if (sending) return [];
    for (let i = messages.length - 1; i >= 0; i -= 1) {
      const m = messages[i];
      if (m.role === 'assistant' && m.answer) return m.answer.followUps;
    }
    return [];
  }, [messages, sending]);

  if (load.status === 'loading') {
    return (
      <>
        <Stack.Screen options={{ title: 'Ask Astrova' }} />
        <Screen>
          <LoadingState label="Opening conversation…" />
        </Screen>
      </>
    );
  }
  if (load.status === 'notfound') {
    return (
      <>
        <Stack.Screen options={{ title: 'Ask Astrova' }} />
        <Screen>
          <EmptyState
            title="Conversation not found"
            message="This conversation may have been deleted."
            actionLabel="Back"
            onAction={() => router.back()}
          />
        </Screen>
      </>
    );
  }
  if (load.status === 'error') {
    return (
      <>
        <Stack.Screen options={{ title: 'Ask Astrova' }} />
        <Screen>
          <ErrorState message={load.message} retryLabel="Back" onRetry={() => router.back()} />
        </Screen>
      </>
    );
  }

  return (
    <>
      <Stack.Screen options={{ title: headerTitle }} />
      <Screen scroll={false} padded={false} stars keyboardAvoiding>
        <FlatList
          ref={listRef}
          data={messages}
          keyExtractor={(m) => m.id}
          renderItem={({ item }) => <MessageItem message={item} />}
          style={styles.list}
          contentContainerStyle={styles.listContent}
          showsVerticalScrollIndicator={false}
          keyboardShouldPersistTaps="handled"
          ListEmptyComponent={
            sending ? null : (
              <View style={styles.intro}>
                <Text variant="heading" style={styles.introTitle}>
                  Ask about your chart
                </Text>
                <Text variant="body" color="secondary">
                  {chart
                    ? 'Your saved chart is loaded. Ask a question below to get a reading grounded in your own planets.'
                    : 'No chart is linked to this conversation, so answers stay general. Calculate a chart for grounded readings.'}
                </Text>
              </View>
            )
          }
          ListFooterComponent={
            <View style={styles.footerArea}>
              {sending ? (
                <View style={styles.thinking}>
                  <Text variant="caption" color="tertiary">
                    Reading your chart…
                  </Text>
                </View>
              ) : null}
              <FollowUps items={followUps} onPick={(q) => void send(q)} disabled={sending} />
            </View>
          }
        />
        <Composer
          value={draft}
          onChangeText={setDraft}
          onSend={() => void send(draft)}
          sending={sending}
          placeholder={chart ? 'Ask about your chart…' : 'Ask a question…'}
        />
      </Screen>
    </>
  );
}

const styles = StyleSheet.create({
  list: { flex: 1 },
  listContent: { paddingHorizontal: 20, paddingTop: 12, paddingBottom: 24, flexGrow: 1 },
  intro: { paddingTop: 24 },
  introTitle: { marginBottom: 8 },
  footerArea: { marginTop: 4 },
  thinking: { marginTop: 16 },
});
