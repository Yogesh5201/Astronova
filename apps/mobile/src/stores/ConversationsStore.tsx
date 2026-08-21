/**
 * ConversationsStore — the in-memory index of Ask Astrova threads (lightweight
 * summaries), backed by the ConversationRepository. Full threads (with all
 * messages) are fetched on demand via `getConversation` when a thread is opened.
 *
 * The store owns only the history list + mutations; the Ask Astrova screen holds
 * the active thread's messages in local state (loaded via `getConversation`) and
 * calls `appendMessage` as turns are added. Everything here is on-device and
 * offline — threads persist across restarts with no network.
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
import type {
  ConversationRecord,
  ConversationSummary,
  NewConversationInput,
  NewMessageInput,
  Message,
} from '@/models';

interface ConversationsContextValue {
  summaries: ConversationSummary[];
  loading: boolean;
  error: string | null;
  refresh: () => Promise<void>;
  createConversation: (input?: NewConversationInput) => Promise<ConversationRecord>;
  getConversation: (id: string) => Promise<ConversationRecord | null>;
  appendMessage: (id: string, input: NewMessageInput) => Promise<Message>;
  renameConversation: (id: string, title: string) => Promise<void>;
  deleteConversation: (id: string) => Promise<void>;
}

const ConversationsContext = createContext<ConversationsContextValue | null>(null);

export function ConversationsProvider({ children }: { children: React.ReactNode }) {
  const { conversations: repo } = useRepositories();
  const [summaries, setSummaries] = useState<ConversationSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSummaries(await repo.listSummaries());
    } catch (e) {
      setError(e instanceof Error ? e.message : 'Could not load conversations.');
    } finally {
      setLoading(false);
    }
  }, [repo]);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  const createConversation = useCallback(
    async (input?: NewConversationInput) => {
      const record = await repo.create(input);
      await refresh();
      return record;
    },
    [repo, refresh],
  );

  const getConversation = useCallback((id: string) => repo.get(id), [repo]);

  const appendMessage = useCallback(
    async (id: string, input: NewMessageInput) => {
      const message = await repo.appendMessage(id, input);
      await refresh();
      return message;
    },
    [repo, refresh],
  );

  const renameConversation = useCallback(
    async (id: string, title: string) => {
      await repo.rename(id, title);
      await refresh();
    },
    [repo, refresh],
  );

  const deleteConversation = useCallback(
    async (id: string) => {
      await repo.delete(id);
      await refresh();
    },
    [repo, refresh],
  );

  const value = useMemo<ConversationsContextValue>(
    () => ({
      summaries,
      loading,
      error,
      refresh,
      createConversation,
      getConversation,
      appendMessage,
      renameConversation,
      deleteConversation,
    }),
    [
      summaries,
      loading,
      error,
      refresh,
      createConversation,
      getConversation,
      appendMessage,
      renameConversation,
      deleteConversation,
    ],
  );

  return (
    <ConversationsContext.Provider value={value}>{children}</ConversationsContext.Provider>
  );
}

export function useConversations(): ConversationsContextValue {
  const ctx = useContext(ConversationsContext);
  if (!ctx) throw new Error('useConversations must be used within a <ConversationsProvider>.');
  return ctx;
}
