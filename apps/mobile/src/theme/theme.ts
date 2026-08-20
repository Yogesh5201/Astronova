/**
 * The composed Astrova theme.
 *
 * A single dark theme ships today (the app is a night-sky experience). The
 * shape is defined as a type so the UI depends on the *contract*, not the
 * concrete values — a light theme (or user-selectable themes) can be added
 * later by producing another object of type `Theme` and swapping it in the
 * provider, with zero screen changes.
 */
import { darkColors, type ColorScheme } from './colors';
import { typography } from './typography';
import {
  spacing,
  radius,
  borderWidth,
  shadow,
  hitSlop,
  minTouchTarget,
} from './spacing';

export interface Theme {
  name: 'dark';
  isDark: boolean;
  colors: ColorScheme;
  typography: typeof typography;
  spacing: typeof spacing;
  radius: typeof radius;
  borderWidth: typeof borderWidth;
  shadow: typeof shadow;
  hitSlop: typeof hitSlop;
  minTouchTarget: number;
}

export const darkTheme: Theme = {
  name: 'dark',
  isDark: true,
  colors: darkColors,
  typography,
  spacing,
  radius,
  borderWidth,
  shadow,
  hitSlop,
  minTouchTarget,
};

/** The active default theme. */
export const defaultTheme = darkTheme;
