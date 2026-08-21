/**
 * Places feature barrel — offline birthplace lookup.
 *   import { searchPlaces, PlaceField, type Place } from '@/features/places';
 */
export {
  searchPlaces,
  foldText,
  formatPlaceLabel,
  formatPlaceContext,
  type PlaceMatch,
} from './search';
export { PlaceField, type PlaceFieldProps, type PlaceFieldErrors } from './PlaceField';
export { type Place } from '@/data/places';
