/**
 * Chart detail — view a saved report.
 *
 * Loads the full record on demand from local storage (the list only holds
 * summaries) and hands it to the display-only <ReportView>. No network call and
 * no recalculation: a saved chart is a frozen snapshot of what the engine
 * returned. Long-press on the list deletes; here the header offers the same.
 */
import React, { useCallback, useEffect, useState } from 'react';
import { Alert, Pressable } from 'react-native';
import { Stack, useLocalSearchParams, useRouter } from 'expo-router';
import { Screen, Text, LoadingState, EmptyState, ErrorState } from '@/components';
import { useTheme } from '@/theme';
import { useCharts } from '@/stores';
import { ReportView } from '@/features/report';
import type { ChartRecord } from '@/models';

type LoadState =
  | { status: 'loading' }
  | { status: 'ready'; record: ChartRecord }
  | { status: 'notfound' }
  | { status: 'error'; message: string };

export default function ChartDetailScreen() {
  const theme = useTheme();
  const router = useRouter();
  const { id } = useLocalSearchParams<{ id: string }>();
  const { getChart, deleteChart } = useCharts();
  const [state, setState] = useState<LoadState>({ status: 'loading' });

  useEffect(() => {
    let active = true;
    setState({ status: 'loading' });
    getChart(id)
      .then((record) => {
        if (!active) return;
        setState(record ? { status: 'ready', record } : { status: 'notfound' });
      })
      .catch((e: unknown) => {
        if (!active) return;
        setState({ status: 'error', message: e instanceof Error ? e.message : 'Could not open this chart.' });
      });
    return () => {
      active = false;
    };
  }, [id, getChart]);

  const onDelete = useCallback(() => {
    Alert.alert('Delete chart', 'Remove this saved chart? This can’t be undone.', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          await deleteChart(id);
          router.back();
        },
      },
    ]);
  }, [deleteChart, id, router]);

  const title = state.status === 'ready' ? state.record.profileName : 'Chart';

  return (
    <>
      <Stack.Screen
        options={{
          title,
          headerRight:
            state.status === 'ready'
              ? () => (
                  <Pressable onPress={onDelete} hitSlop={12} accessibilityRole="button" accessibilityLabel="Delete chart">
                    <Text variant="label" color="danger">
                      Delete
                    </Text>
                  </Pressable>
                )
              : undefined,
        }}
      />
      {state.status === 'loading' ? (
        <Screen>
          <LoadingState label="Opening chart…" />
        </Screen>
      ) : state.status === 'notfound' ? (
        <Screen>
          <EmptyState
            title="Chart not found"
            message="This chart may have been deleted."
            actionLabel="Back to charts"
            onAction={() => router.back()}
          />
        </Screen>
      ) : state.status === 'error' ? (
        <Screen>
          <ErrorState message={state.message} retryLabel="Back" onRetry={() => router.back()} />
        </Screen>
      ) : (
        <Screen scroll stars>
          <ReportView
            report={state.record.report}
            profileName={state.record.profileName}
            label={state.record.label}
            birth={state.record.birth}
            createdAt={state.record.createdAt}
          />
        </Screen>
      )}
    </>
  );
}
