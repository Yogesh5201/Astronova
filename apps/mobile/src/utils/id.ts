/**
 * Local id generation.
 *
 * Produces short, sortable-ish, collision-resistant ids for on-device records.
 * These are NOT cryptographic UUIDs — they only need to be unique within one
 * device's local store. A cloud-sync driver can remap or reissue ids later.
 */
export function generateId(prefix?: string): string {
  const time = Date.now().toString(36);
  const rand =
    Math.random().toString(36).slice(2, 10) + Math.random().toString(36).slice(2, 6);
  const id = `${time}-${rand}`;
  return prefix ? `${prefix}_${id}` : id;
}
