/**
 * Font loading for Astrova.
 *
 * Fraunces (display serif) and Inter (body sans) are bundled via
 * @expo-google-fonts packages, so they load reliably offline — no network
 * fetch at runtime. `useAppFonts` wraps expo-font's `useFonts` and returns a
 * simple ready flag the root layout uses to gate the first paint behind a
 * branded loading view.
 */
import { useFonts } from 'expo-font';
import {
  Fraunces_400Regular,
  Fraunces_500Medium,
  Fraunces_600SemiBold,
  Fraunces_700Bold,
} from '@expo-google-fonts/fraunces';
import {
  Inter_400Regular,
  Inter_500Medium,
  Inter_600SemiBold,
  Inter_700Bold,
} from '@expo-google-fonts/inter';

/** The full font map registered with expo-font. Keys become fontFamily names. */
export const fontAssets = {
  Fraunces_400Regular,
  Fraunces_500Medium,
  Fraunces_600SemiBold,
  Fraunces_700Bold,
  Inter_400Regular,
  Inter_500Medium,
  Inter_600SemiBold,
  Inter_700Bold,
} as const;

/**
 * Load app fonts.
 * @returns `[fontsReady, error]` — `fontsReady` is true once fonts are usable
 * (or loading failed, so we never hard-block the UI on a font error).
 */
export function useAppFonts(): [boolean, Error | null] {
  const [loaded, error] = useFonts(fontAssets);
  return [loaded || error != null, error ?? null];
}
