/**
 * Charts home — the list of saved charts (the on-device index).
 *
 * Reads lightweight summaries from the ChartsStore (full reports load only when
 * a chart is opened). Tap a chart to view its report; long-press to delete.
 * Everything here is local: no network call is made to list saved charts.
 */
import React, { useCallback } from 'react';
import { Alert, FlatList, RefreshControl, StyleSheet, View } from 'react-native';
import { useFocusEffect, useRouter } from 'expo-router';
import { Screen, Text, Button, Card, ListRow, SignGlyph, LoadingState, EmptyState, ErrorState } from '@/components';
import { useTheme } from '@/theme';
import { useCharts } from '@/stores';
import { isoToDate } from '@/features/report';
import type { ChartSummary } from '@/models';

export default function ChartsHome() {
  const theme = useTheme();
  const router = useRouter();
  const { summaries, loading, error, refresh, deleteChart } = useCharts();

  // Refresh whenever the tab regains focus (e.g. after creating/deleting).
  useFocusEffect(
    useCallback(() => {
      void refresh();
    }, [refresh]),
  );

  const confirmDelete = useCallback(
    (item: ChartSummary) => {
      Alert.alert(
        'Delete chart',
        `Remove “${item.profileName} · ${item.label}”? This can’t be undone.`,
        [
          { text: 'Cancel', style: 'cancel' },
          { text: 'Delete', style: 'destructive', onPress: () => void deleteChart(item.id) },
        ],
      );
    },
    [deleteChart],
  );

  const renderItem = useCallback(
    ({ item }: { item: ChartSummary }) => {
      const date = isoToDate(item.createdAt);
      const subtitle = [
        item.label,
        date,
        item.ascendantSign ? `Asc ${item.ascendantSign}` : null,
        item.moonSign ? `Moon ${item.moonSign}` : null,
      ]
        .filter(Boolean)
        .join('  ·  ');
      return (
        <Card style={styles.item}>
          <ListRow
            title={item.profileName}
            subtitle={subtitle}
            left={<SignGlyph sign={item.ascendantSign} size={22} ring />}
            onPress={() => router.push(`/chart/${item.id}`)}
            onLongPress={() => confirmDelete(item)}
            showChevron
            divider={false}
          />
        </Card>
      );
    },
    [router, confirmDelete],
  );

  const header = (
    <View style={styles.header}>
      <Text variant="overline" color="accent">
        Astrova
      </Text>
      <Text variant="displayLg" style={styles.title}>
        Charts
      </Text>
      <Button
        title="New chart"
        onPress={() => router.push('/profile/new')}
        style={styles.newButton}
      />

      <Button
        title="Check Compatibility"
        onPress={() => router.push('/compatibility')}
        variant="secondary"
        style={styles.newButton}
      />
    </View>

  );

  // First load (no data yet) → full-screen states.
  if (loading && summaries.length === 0) {
    return (
      <Screen>
        {header}
        <LoadingState label="Loading your charts…" />
      </Screen>
    );
  }

  if (error && summaries.length === 0) {
    return (
      <Screen>
        {header}
        <ErrorState message={error} onRetry={() => void refresh()} />
      </Screen>
    );
  }

  return (
    <Screen scroll={false} padded={false}>
      <FlatList
        data={summaries}
        keyExtractor={(item) => item.id}
        renderItem={renderItem}
        ListHeaderComponent={header}
        ListEmptyComponent={
          <EmptyState
            icon={<SignGlyph sign={null} size={40} />}
            title="No charts yet"
            message="Create a birth profile and calculate its chart. It’s saved right here on your device."
            actionLabel="Create your first chart"
            onAction={() => router.push('/profile/new')}
          />
        }
        style={styles.list}
        contentContainerStyle={styles.listContent}
        showsVerticalScrollIndicator={false}
        refreshControl={
          <RefreshControl
            refreshing={loading}
            onRefresh={() => void refresh()}
            tintColor={theme.colors.accent.base}
          />
        }
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  header: { marginBottom: 16 },
  title: { marginTop: 4 },
  newButton: { marginTop: 20 },
  list: { flex: 1 },
  listContent: { paddingHorizontal: 20, paddingTop: 8, paddingBottom: 48, flexGrow: 1 },
  item: { marginBottom: 12 },
});
