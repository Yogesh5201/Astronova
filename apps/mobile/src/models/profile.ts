/**
 * Profile — a saved person (a birth moment + place the user cares about).
 *
 * The birth data is stored exactly in the API's request shape, so creating a
 * chart is a direct pass-through with no lossy translation.
 */
import type { BirthDataInput } from '@/contract';

export interface Profile {
  id: string;
  /** Display name for the person (e.g. "Aarav", "Mom"). */
  name: string;
  birth: BirthDataInput;
  notes?: string;
  /** ISO timestamps. */
  createdAt: string;
  updatedAt: string;
}

/** Fields the caller supplies when creating a profile. */
export interface NewProfileInput {
  name: string;
  birth: BirthDataInput;
  notes?: string;
}

/** Fields that can be patched on an existing profile. */
export type ProfilePatch = Partial<NewProfileInput>;
