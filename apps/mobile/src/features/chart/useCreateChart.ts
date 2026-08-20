/**
 * useCreateChart — orchestrates the one flow that touches every layer:
 *
 *   1. POST the birth data to the stateless API for calculation
 *   2. On success, create the birth Profile locally
 *   3. Persist the returned report as a saved Chart (verbatim) on-device
 *
 * Calculation happens BEFORE any local write, so a failed/cancelled request
 * never leaves an orphan profile behind. The API client already validates the
 * 200 body against the report contract (a hard failure, never a fabrication),
 * so by the time we save, the report is structurally sound.
 *
 * No calculation is done here — the engine (via the API) is the source of
 * truth. This hook only sequences network + local storage.
 */
import { useCallback, useEffect, useRef, useState } from 'react';
import { useApi } from '@/api';
import { useProfiles, useCharts } from '@/stores';
import type { BirthDataInput } from '@/contract';
import type { ChartRecord } from '@/models';

export type CreateChartStatus = 'idle' | 'submitting' | 'success' | 'error';

export interface CreateChartInput {
  name: string;
  birth: BirthDataInput;
  /** Human label for the saved chart. Defaults to "Natal chart". */
  label?: string;
  notes?: string;
}

export interface UseCreateChart {
  status: CreateChartStatus;
  error: Error | null;
  record: ChartRecord | null;
  submitting: boolean;
  submit: (input: CreateChartInput) => Promise<ChartRecord | null>;
  reset: () => void;
}

export function useCreateChart(): UseCreateChart {
  const api = useApi();
  const { createProfile } = useProfiles();
  const { saveChart } = useCharts();

  const [status, setStatus] = useState<CreateChartStatus>('idle');
  const [error, setError] = useState<Error | null>(null);
  const [record, setRecord] = useState<ChartRecord | null>(null);

  const abortRef = useRef<AbortController | null>(null);
  const mountedRef = useRef(true);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      abortRef.current?.abort();
    };
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.abort();
    abortRef.current = null;
    setStatus('idle');
    setError(null);
    setRecord(null);
  }, []);

  const submit = useCallback(
    async (input: CreateChartInput): Promise<ChartRecord | null> => {
      // Cancel any in-flight attempt before starting a new one.
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      setStatus('submitting');
      setError(null);
      setRecord(null);

      try {
        // 1. Calculate (stateless API). Throws ApiError on any failure.
        const report = await api.postChart({ birth: input.birth }, controller.signal);

        // If unmounted or superseded while awaiting, abandon quietly.
        if (!mountedRef.current || abortRef.current !== controller) return null;

        // 2. Persist the profile locally.
        const profile = await createProfile({
          name: input.name.trim(),
          birth: input.birth,
          notes: input.notes?.trim() ? input.notes.trim() : undefined,
        });

        // 3. Persist the chart (report stored verbatim).
        const saved = await saveChart({
          profileId: profile.id,
          profileName: profile.name,
          label: input.label?.trim() || 'Natal chart',
          birth: input.birth,
          apiBaseUrl: api.getBaseUrl(),
          report,
        });

        if (!mountedRef.current || abortRef.current !== controller) return saved;

        setRecord(saved);
        setStatus('success');
        return saved;
      } catch (e) {
        if (mountedRef.current && abortRef.current === controller) {
          setError(e instanceof Error ? e : new Error('Could not create the chart.'));
          setStatus('error');
        }
        return null;
      } finally {
        if (abortRef.current === controller) abortRef.current = null;
      }
    },
    [api, createProfile, saveChart],
  );

  return {
    status,
    error,
    record,
    submitting: status === 'submitting',
    submit,
    reset,
  };
}
