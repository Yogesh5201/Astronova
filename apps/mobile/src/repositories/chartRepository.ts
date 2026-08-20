/**
 * LocalChartRepository — charts persisted as:
 *   - one INDEX blob of lightweight ChartSummary entries (fast home list), and
 *   - one per-chart blob holding the FULL ChartRecord (large report; loaded on
 *     demand when a chart is opened).
 * This keeps boot cheap and memory low even with many saved reports.
 */
import {
  type StorageDriver,
  StorageKeys,
  serialize,
  deserialize,
  deserializeOrNull,
} from '@/storage';
import { type ChartRecord, type ChartSummary, type SaveChartInput, summarize } from '@/models';
import { generateId } from '@/utils/id';
import type { ChartRepository } from './types';

export class LocalChartRepository implements ChartRepository {
  constructor(private readonly driver: StorageDriver) {}

  private async readIndex(): Promise<ChartSummary[]> {
    return deserialize<ChartSummary[]>(await this.driver.getItem(StorageKeys.chartIndex), []);
  }

  private async writeIndex(list: ChartSummary[]): Promise<void> {
    await this.driver.setItem(StorageKeys.chartIndex, serialize(list));
  }

  async listSummaries(): Promise<ChartSummary[]> {
    const index = await this.readIndex();
    // Newest first.
    return index.sort((a, b) => b.createdAt.localeCompare(a.createdAt));
  }

  async get(id: string): Promise<ChartRecord | null> {
    return deserializeOrNull<ChartRecord>(await this.driver.getItem(StorageKeys.chartItem(id)));
  }

  async save(input: SaveChartInput): Promise<ChartRecord> {
    const record: ChartRecord = {
      id: generateId('chart'),
      createdAt: new Date().toISOString(),
      ...input,
    };
    await this.driver.setItem(StorageKeys.chartItem(record.id), serialize(record));
    const index = await this.readIndex();
    index.push(summarize(record));
    await this.writeIndex(index);
    return record;
  }

  async delete(id: string): Promise<void> {
    await this.driver.removeItem(StorageKeys.chartItem(id));
    const index = await this.readIndex();
    await this.writeIndex(index.filter((s) => s.id !== id));
  }

  async deleteByProfile(profileId: string): Promise<void> {
    const index = await this.readIndex();
    const itemKeys = index
      .filter((s) => s.profileId === profileId)
      .map((s) => StorageKeys.chartItem(s.id));
    if (itemKeys.length > 0) await this.driver.multiRemove(itemKeys);
    await this.writeIndex(index.filter((s) => s.profileId !== profileId));
  }
}
