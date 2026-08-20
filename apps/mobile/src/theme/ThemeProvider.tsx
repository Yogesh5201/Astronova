/**
 * Theme context + hooks.
 *
 * `ThemeProvider` supplies the active theme (dark by default). `useTheme`
 * reads it. `makeStyles` builds a themed StyleSheet hook — define styles once,
 * outside the component, and they recompute only if the theme object changes:
 *
 *   const useStyles = makeStyles((t) => ({
 *     card: { backgroundColor: t.colors.bg.raised, padding: t.spacing.lg },
 *   }));
 *   function Card() {
 *     const styles = useStyles();
 *     return <View style={styles.card} />;
 *   }
 */
import React, { createContext, useContext, useMemo } from 'react';
import { StyleSheet } from 'react-native';
import { defaultTheme, type Theme } from './theme';

const ThemeContext = createContext<Theme>(defaultTheme);

export interface ThemeProviderProps {
  children: React.ReactNode;
  /** Override the theme (e.g. a future light theme). Defaults to dark. */
  theme?: Theme;
}

export function ThemeProvider({ children, theme = defaultTheme }: ThemeProviderProps) {
  return <ThemeContext.Provider value={theme}>{children}</ThemeContext.Provider>;
}

/** Read the active theme. */
export function useTheme(): Theme {
  return useContext(ThemeContext);
}

/**
 * Create a themed-styles hook. Call `makeStyles` at module scope; call the
 * returned hook inside the component.
 */
export function makeStyles<T extends StyleSheet.NamedStyles<T>>(
  factory: (theme: Theme) => T,
): () => T {
  return function useStyles(): T {
    const theme = useTheme();
    return useMemo(() => StyleSheet.create<T>(factory(theme)), [theme]);
  };
}
