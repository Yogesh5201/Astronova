/**
 * Astrova typography — a two-family system.
 *
 *  - Fraunces (a warm, high-contrast serif) for display/headings: gives the
 *    app its editorial, "celestial almanac" character.
 *  - Inter (a neutral grotesque) for body, labels, and data: highly legible
 *    at small sizes and on dense chart tables.
 *
 * Font family strings below MUST match the names registered by `useFonts`
 * (see theme/fonts.ts). Because each family name already encodes its weight,
 * presets deliberately do NOT set `fontWeight` — mixing a custom family with
 * `fontWeight` is unreliable on Android.
 */
import type { TextStyle } from 'react-native';

export const fontFamily = {
  // Serif display (Fraunces)
  displayRegular: 'Fraunces_400Regular',
  displayMedium: 'Fraunces_500Medium',
  displaySemibold: 'Fraunces_600SemiBold',
  displayBold: 'Fraunces_700Bold',
  // Sans body (Inter)
  bodyRegular: 'Inter_400Regular',
  bodyMedium: 'Inter_500Medium',
  bodySemibold: 'Inter_600SemiBold',
  bodyBold: 'Inter_700Bold',
} as const;

/**
 * Named type presets, keyed by role. Spread a preset into a Text style; apply
 * color separately (via the themed <Text> component) so one preset works on
 * any background.
 */
export const typography = {
  /** Oversized zodiac glyph (e.g. the ascendant sign mark). */
  glyph: {
    fontFamily: fontFamily.displayRegular,
    fontSize: 72,
    lineHeight: 78,
  },
  displayLg: {
    fontFamily: fontFamily.displaySemibold,
    fontSize: 40,
    lineHeight: 46,
    letterSpacing: -0.5,
  },
  display: {
    fontFamily: fontFamily.displaySemibold,
    fontSize: 32,
    lineHeight: 38,
    letterSpacing: -0.4,
  },
  title: {
    fontFamily: fontFamily.displaySemibold,
    fontSize: 26,
    lineHeight: 32,
    letterSpacing: -0.3,
  },
  heading: {
    fontFamily: fontFamily.displaySemibold,
    fontSize: 20,
    lineHeight: 26,
    letterSpacing: -0.2,
  },
  subheading: {
    fontFamily: fontFamily.bodySemibold,
    fontSize: 16,
    lineHeight: 22,
  },
  bodyLg: {
    fontFamily: fontFamily.bodyRegular,
    fontSize: 17,
    lineHeight: 26,
  },
  body: {
    fontFamily: fontFamily.bodyRegular,
    fontSize: 15,
    lineHeight: 23,
  },
  bodyStrong: {
    fontFamily: fontFamily.bodyMedium,
    fontSize: 15,
    lineHeight: 23,
  },
  label: {
    fontFamily: fontFamily.bodySemibold,
    fontSize: 13,
    lineHeight: 18,
    letterSpacing: 0.2,
  },
  caption: {
    fontFamily: fontFamily.bodyRegular,
    fontSize: 13,
    lineHeight: 18,
  },
  overline: {
    fontFamily: fontFamily.bodySemibold,
    fontSize: 11,
    lineHeight: 14,
    letterSpacing: 1.5,
    textTransform: 'uppercase',
  },
  /** Tabular numerics for degrees / coordinates so columns align. */
  degree: {
    fontFamily: fontFamily.bodyMedium,
    fontSize: 15,
    lineHeight: 20,
    fontVariant: ['tabular-nums'],
  },
  degreeSm: {
    fontFamily: fontFamily.bodyMedium,
    fontSize: 13,
    lineHeight: 18,
    fontVariant: ['tabular-nums'],
  },
} satisfies Record<string, TextStyle>;

export type TypographyPreset = keyof typeof typography;
