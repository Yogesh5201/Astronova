/**
 * Astrova spacing, radii, borders, and elevation tokens.
 *
 * Spacing follows a 4pt rhythm. Elevation on a dark UI is expressed as a soft
 * gold-tinted glow rather than a hard drop shadow, reinforcing the celestial
 * feel. Each shadow token is cross-platform (iOS shadow* + Android elevation).
 */
import { Platform, StyleSheet, type ViewStyle } from 'react-native';

/** 4pt spacing scale, named by t-shirt size. */
export const spacing = {
  none: 0,
  xxs: 2,
  xs: 4,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  '2xl': 24,
  '3xl': 32,
  '4xl': 40,
  '5xl': 48,
  '6xl': 64,
  '7xl': 80,
} as const;

/** Corner radii. */
export const radius = {
  none: 0,
  sm: 8,
  md: 12,
  lg: 16,
  xl: 20,
  '2xl': 28,
  pill: 999,
} as const;

/** Border widths (hairline honors device pixel density). */
export const borderWidth = {
  hairline: StyleSheet.hairlineWidth,
  thin: 1,
  thick: 2,
} as const;

/** Standard hit target for tappable controls (accessibility floor). */
export const hitSlop = { top: 8, bottom: 8, left: 8, right: 8 } as const;
export const minTouchTarget = 44;

type ShadowToken = Pick<
  ViewStyle,
  'shadowColor' | 'shadowOffset' | 'shadowOpacity' | 'shadowRadius' | 'elevation'
>;

const makeGlow = (
  shadowColor: string,
  opacity: number,
  blur: number,
  elevation: number,
): ShadowToken =>
  Platform.select<ShadowToken>({
    ios: {
      shadowColor,
      shadowOffset: { width: 0, height: blur / 3 },
      shadowOpacity: opacity,
      shadowRadius: blur,
    },
    android: { elevation, shadowColor },
    default: {},
  }) as ShadowToken;

/** Elevation as soft glow. `glow*` are gold-tinted; `ambient` is neutral. */
export const shadow = {
  none: { shadowColor: 'transparent', elevation: 0 } as ShadowToken,
  ambient: makeGlow('#000000', 0.35, 12, 4),
  card: makeGlow('#000000', 0.30, 16, 6),
  raised: makeGlow('#000000', 0.40, 24, 10),
  glow: makeGlow('#E9C46A', 0.35, 18, 8), // gold halo (accent surfaces)
  glowStrong: makeGlow('#E9C46A', 0.55, 26, 12),
} as const;

export type Spacing = keyof typeof spacing;
export type Radius = keyof typeof radius;
