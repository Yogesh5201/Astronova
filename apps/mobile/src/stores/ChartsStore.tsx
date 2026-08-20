/**
 * ChartsStore — the in-memory index of saved charts (lightweight summaries),
 * backed by the ChartRepository. Full report records are fetched on demand via
 * `getChart` (they are large and loaded only when a chart is opened).
 */
import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from 'react';
import { useRepositories } from '@/repositories';
import type { ChartRecord, ChartSummary, SaveChartInput } from '@/models';

interface ChartsContextValue {
  summaries: ChartSummary[];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  saveChart: (input: SaveChartInput) => Promise<ChartRecord>;
  getChart: (id: string) => Promise<ChartRecord | null>;
  deleteChart: (id: string) => Promise<void>;
}

const ChartsContext = createContext<ChartsContextValue | null>(null);

export function ChartsProvider({ children }: { children: React.ReactNode }) {
  const { charts: repo } = useRepositories();
  const [summaries, setSummaries] = useState<ChartSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSummaries(await repo.listSummaries());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load saved charts.');
    } finally {
      setLoading(false);
    }
  }, [repo]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const saveChart = useCallback(
    async (input: SaveChartInput) => {
      const record = await repo.save(input);
      await refresh();
      return record;
    },
    [repo, refresh],
  );

  const getChart = useCallback((id: string) => repo.get(id), [repo]);

  const deleteChart = useCallback(
    async (id: string) => {
      await repo.delete(id);
      await refresh();
    },
    [repo, refresh],
  );

  const value = useMemo<ChartsContextValue>(
    () => ({ summaries, loading, error, refresh, saveChart, getChart, deleteChart }),
    [summaries, loading, error, refresh, saveChart, getChart, deleteChart],
  );

  return <ChartsContext.Provider value={value}>{children}</ChartsContext.Provider>;
}

export function useCharts(): ChartsContextValue {
  const ctx = useContext(ChartsContext);
  if (!ctx) throw new Error('useCharts must be used within a <ChartsProvider>.');
  return ctx;
}
