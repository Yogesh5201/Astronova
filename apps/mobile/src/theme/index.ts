/**
 * Theme barrel — the single import surface for design tokens.
 *   import { useTheme, makeStyles, typography } from '@/theme';
 */
export { palette, darkColors, type ColorScheme } from './colors';
export { fontFamily, typography, type TypographyPreset } from './typography';
export {
  spacing,
  radius,
  borderWidth,
  shadow,
  hitSlop,
  minTouchTarget,
  type Spacing,
  type Radius,
} from './spacing';
export { darkTheme, defaultTheme, type Theme } from './theme';
export { ThemeProvider, useTheme, makeStyles, type ThemeProviderProps } from './ThemeProvider';
export { fontAssets, useAppFonts } from './fonts';
