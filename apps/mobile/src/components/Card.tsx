/**
 * Card — a raised surface for grouping content. Optionally pressable (renders a
 * Pressable with a subtle pressed state) and optionally "glowing" (a gold halo
 * used to draw the eye to a hero surface, e.g. the ascendant summary).
 */
import React from 'react';
import { Pressable, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme } from '@/theme';

export interface CardProps {
  children: React.ReactNode;
  onPress?: () => void;
  onLongPress?: () => void;
  /** Add a gold halo + accent border to spotlight the surface. */
  glow?: boolean;
  /** Apply interior padding. Defaults to true. */
  padded?: boolean;
  style?: StyleProp<ViewStyle>;
  accessibilityLabel?: string;
  testID?: string;
}

export function Card({
  children,
  onPress,
  onLongPress,
  glow = false,
  padded = true,
  style,
  accessibilityLabel,
  testID,
}: CardProps) {
  const theme = useTheme();

  const base: ViewStyle = {
    backgroundColor: theme.colors.bg.raised,
    borderRadius: theme.radius.lg,
    borderWidth: theme.borderWidth.thin,
    borderColor: glow ? theme.colors.border.subtle : theme.colors.border.default,
    padding: padded ? theme.spacing.xl : 0,
    ...(glow ? theme.shadow.glow : theme.shadow.card),
  };

  if (!onPress && !onLongPress) {
    return (
      <View style={[base, style]} testID={testID}>
        {children}
      </View>
    );
  }

  return (
    <Pressable
      onPress={onPress}
      onLongPress={onLongPress}
      accessibilityRole="button"
      accessibilityLabel={accessibilityLabel}
      testID={testID}
      style={({ pressed }) => [
        base,
        pressed
          ? { backgroundColor: theme.colors.bg.pressed, borderColor: theme.colors.border.strong }
          : null,
        style,
      ]}
    >
      {children}
    </Pressable>
  );
}
