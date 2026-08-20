/**
 * Screen — the standard page container. It paints the celestial backdrop (sky
 * gradient + starfield), handles safe-area insets, and offers scrolling and
 * keyboard-avoidance so individual screens stay focused on their content.
 *
 *   <Screen>...</Screen>                       // static, padded, with stars
 *   <Screen scroll>...</Screen>                // scrollable
 *   <Screen scroll keyboardAvoiding>...</Screen> // forms
 */
import React from 'react';
import {
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  StyleSheet,
  View,
  type RefreshControlProps,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { SafeAreaView, type Edge } from 'react-native-safe-area-context';
import { useTheme } from '@/theme';
import { Starfield } from './Starfield';

export interface ScreenProps {
  children: React.ReactNode;
  /** Render content in a ScrollView. Defaults to false (static). */
  scroll?: boolean;
  /** Apply horizontal gutters. Defaults to true. */
  padded?: boolean;
  /** Show the ambient starfield. Defaults to true. */
  stars?: boolean;
  starDensity?: 'low' | 'medium' | 'high';
  /** Safe-area edges to inset. Defaults to top/left/right. */
  edges?: readonly Edge[];
  /** Wrap content in a KeyboardAvoidingView (use on form screens). */
  keyboardAvoiding?: boolean;
  /** Pull-to-refresh control, forwarded to the ScrollView (scroll only). */
  refreshControl?: React.ReactElement<RefreshControlProps>;
  style?: StyleProp<ViewStyle>;
  contentContainerStyle?: StyleProp<ViewStyle>;
  testID?: string;
}

export function Screen({
  children,
  scroll = false,
  padded = true,
  stars = true,
  starDensity = 'medium',
  edges = ['top', 'left', 'right'],
  keyboardAvoiding = false,
  refreshControl,
  style,
  contentContainerStyle,
  testID,
}: ScreenProps) {
  const theme = useTheme();
  const gutter = padded ? theme.spacing.xl : 0;

  const body = scroll ? (
    <ScrollView
      style={styles.flex}
      contentContainerStyle={[
        {
          paddingHorizontal: gutter,
          paddingTop: theme.spacing.lg,
          paddingBottom: theme.spacing['5xl'],
        },
        contentContainerStyle,
      ]}
      keyboardShouldPersistTaps="handled"
      showsVerticalScrollIndicator={false}
      refreshControl={refreshControl}
    >
      {children}
    </ScrollView>
  ) : (
    <View
      style={[
        styles.flex,
        { paddingHorizontal: gutter, paddingTop: theme.spacing.lg },
        contentContainerStyle,
      ]}
    >
      {children}
    </View>
  );

  return (
    <View style={[styles.flex, { backgroundColor: theme.colors.bg.base }, style]} testID={testID}>
      <LinearGradient colors={theme.colors.gradient.sky} style={StyleSheet.absoluteFill} />
      {stars ? <Starfield density={starDensity} /> : null}
      <SafeAreaView style={styles.flex} edges={edges}>
        {keyboardAvoiding ? (
          <KeyboardAvoidingView
            style={styles.flex}
            behavior={Platform.OS === 'ios' ? 'padding' : undefined}
          >
            {body}
          </KeyboardAvoidingView>
        ) : (
          body
        )}
      </SafeAreaView>
    </View>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1 },
});
