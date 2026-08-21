/**
 * LocalConversationRepository — Ask Astrova threads persisted as:
 *   - one INDEX blob of lightweight ConversationSummary entries (the history
 *     list), and
 *   - one per-conversation blob holding the FULL ConversationRecord (metadata +
 *     all messages), loaded on demand when a thread is opened.
 *
 * This mirrors the chart repository's index/item split so history stays cheap to
 * list and threads load only when opened. Every write is a full-blob rewrite
 * (threads are small); a future SQLite/MMKV driver can optimize without touching
 * this interface. All persistence is on-device and offline — no network.
 */
import {
  type StorageDriver,
  StorageKeys,
  serialize,
  deserialize,
  deserializeOrNull,
} from '@/storage';
import {
  type ConversationRecord,
  type ConversationSummary,
  type NewConversationInput,
  type NewMessageInput,
  type Message,
  deriveTitle,
  summarizeConversation,
} from '@/models';
import { generateId } from '@/utils/id';
import type { ConversationRepository } from './types';

const DEFAULT_TITLE = 'New conversation';

export class LocalConversationRepository implements ConversationRepository {
  constructor(private readonly driver: StorageDriver) {}

  private async readIndex(): Promise<ConversationSummary[]> {
    return deserialize<ConversationSummary[]>(
      await this.driver.getItem(StorageKeys.conversationIndex),
      [],
    );
  }

  private async writeIndex(list: ConversationSummary[]): Promise<void> {
    await this.driver.setItem(StorageKeys.conversationIndex, serialize(list));
  }

  /** Rewrite the record blob and upsert its summary into the index. */
  private async persist(record: ConversationRecord): Promise<void> {
    await this.driver.setItem(StorageKeys.conversationItem(record.id), serialize(record));
    const summary = summarizeConversation(record);
    const index = await this.readIndex();
    const at = index.findIndex((s) => s.id === record.id);
    if (at >= 0) index[at] = summary;
    else index.push(summary);
    await this.writeIndex(index);
  }

  async listSummaries(): Promise<ConversationSummary[]> {
    const index = await this.readIndex();
    // Most recently updated first.
    return index.sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
  }

  async get(id: string): Promise<ConversationRecord | null> {
    return deserializeOrNull<ConversationRecord>(
      await this.driver.getItem(StorageKeys.conversationItem(id)),
    );
  }

  async create(input: NewConversationInput = {}): Promise<ConversationRecord> {
    const now = new Date().toISOString();
    const record: ConversationRecord = {
      id: generateId('conv'),
      profileId: input.profileId,
      chartId: input.chartId,
      title: input.title?.trim() || DEFAULT_TITLE,
      createdAt: now,
      updatedAt: now,
      messages: [],
    };
    await this.persist(record);
    return record;
  }

  async appendMessage(id: string, input: NewMessageInput): Promise<Message> {
    const record = await this.get(id);
    if (!record) throw new Error(`Conversation not found: ${id}`);

    const message: Message = {
      id: generateId('msg'),
      role: input.role,
      text: input.text,
      createdAt: new Date().toISOString(),
      ...(input.answer ? { answer: input.answer } : {}),
    };
    record.messages.push(message);
    record.updatedAt = message.createdAt;

    // The first user turn names an untitled thread.
    if (
      input.role === 'user' &&
      (record.title === DEFAULT_TITLE || record.title.length === 0) &&
      input.text.trim().length > 0
    ) {
      record.title = deriveTitle(input.text);
    }

    await this.persist(record);
    return message;
  }

  async rename(id: string, title: string): Promise<void> {
    const record = await this.get(id);
    if (!record) throw new Error(`Conversation not found: ${id}`);
    record.title = title.trim() || record.title;
    record.updatedAt = new Date().toISOString();
    await this.persist(record);
  }

  async delete(id: string): Promise<void> {
    await this.driver.removeItem(StorageKeys.conversationItem(id));
    const index = await this.readIndex();
    await this.writeIndex(index.filter((s) => s.id !== id));
  }

  async deleteByProfile(profileId: string): Promise<void> {
    const index = await this.readIndex();
    const itemKeys = index
      .filter((s) => s.profileId === profileId)
      .map((s) => StorageKeys.conversationItem(s.id));
    if (itemKeys.length > 0) await this.driver.multiRemove(itemKeys);
    await this.writeIndex(index.filter((s) => s.profileId !== profileId));
  }
}
