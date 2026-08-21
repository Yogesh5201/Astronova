/**
 * Root layout — the app shell.
 *
 * Wrapping order (outermost → in):
 *   GestureHandlerRootView   (required by the native stack navigator)
 *     SafeAreaProvider       (insets for notches / home indicators)
 *       ThemeProvider        (celestial-dark tokens; no fonts needed)
 *         [gate on fonts]    (branded splash until Fraunces/Inter are ready)
 *           AppProviders     (repositories → preferences → api → profiles → charts)
 *             Stack          (file-based routes)
 *
 * First paint is gated on `useAppFonts()` so the display serif never flashes a
 * fallback face. AppProviders mounts only after fonts are ready, which also
 * gives storage a beat to hydrate.
 */
import React from 'react';
import { ActivityIndicator, StyleSheet, Text as RNText, View } from 'react-native';
import { Stack } from 'expo-router';
import { StatusBar } from 'expo-status-bar';
import { GestureHandlerRootView } from 'react-native-gesture-handler';
import { SafeAreaProvider } from 'react-native-safe-area-context';
import { ThemeProvider, useTheme, useAppFonts } from '@/theme';
import { AppProviders } from '@/stores';

function RootStack() {
  const theme = useTheme();
  return (
    <Stack
      screenOptions={{
        headerStyle: { backgroundColor: theme.colors.bg.base },
        headerTintColor: theme.colors.accent.base,
        headerTitleStyle: {
          color: theme.colors.text.primary,
          fontFamily: theme.typography.heading.fontFamily,
          fontSize: 18,
        },
        headerShadowVisible: false,
        contentStyle: { backgroundColor: theme.colors.bg.base },
      }}
    >
      <Stack.Screen name="(tabs)" options={{ headerShown: false }} />
      <Stack.Screen name="profile/new" options={{ title: 'New chart', presentation: 'modal' }} />
      <Stack.Screen name="chart/[id]" options={{ title: 'Chart' }} />
      <Stack.Screen name="ask/[id]" options={{ title: 'Ask Astrova' }} />
      <Stack.Screen name="+not-found" options={{ title: 'Not found' }} />
    </Stack>
  );
}

/** Minimal branded splash shown while fonts load (system font only). */
function BootSplash() {
  const theme = useTheme();
  return (
    <View style={[styles.splash, { backgroundColor: theme.colors.bg.base }]}>
      <RNText style={[styles.splashWordmark, { color: theme.colors.text.primary }]}>Astrova</RNText>
      <ActivityIndicator color={theme.colors.accent.base} style={styles.splashSpinner} />
    </View>
  );
}

export default function RootLayout() {
  const [fontsReady] = useAppFonts();
  return (
    <GestureHandlerRootView style={styles.flex}>
      <SafeAreaProvider>
        <ThemeProvider>
          <StatusBar style="light" />
          {fontsReady ? (
            <AppProviders>
              <RootStack />
            </AppProviders>
          ) : (
            <BootSplash />
          )}
        </ThemeProvider>
      </SafeAreaProvider>
    </GestureHandlerRootView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
  splash: { flex: 1, alignItems: 'center', justifyContent: 'center' },
  splashWordmark: { fontSize: 30, letterSpacing: 1, fontWeight: '600' },
  splashSpinner: { marginTop: 20 },
});
