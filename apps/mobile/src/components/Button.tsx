/**
 * Button — the primary action control.
 *
 *   primary   gold fill, dark label — the one main action on a screen
 *   secondary raised surface, hairline border — supporting actions
 *   ghost     transparent, accent label — low-emphasis / inline actions
 *   danger    soft coral (never a harsh red) — destructive actions
 *
 * Meets the 44pt touch-target floor (sm adds hitSlop), shows a spinner while
 * `loading`, and blocks presses while loading or disabled.
 */
import React from 'react';
import {
  ActivityIndicator,
  Pressable,
  StyleSheet,
  View,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import { useTheme, type Theme } from '@/theme';
import { withAlpha } from '@/utils/color';
import { Text, type TextColor } from './Text';

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger';
export type ButtonSize = 'sm' | 'md' | 'lg';

export interface ButtonProps {
  title: string;
  onPress?: () => void;
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  disabled?: boolean;
  fullWidth?: boolean;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
  style?: StyleProp<ViewStyle>;
  accessibilityLabel?: string;
  testID?: string;
}

const HEIGHT: Record<ButtonSize, number> = { sm: 36, md: 48, lg: 56 };

function surfaceFor(theme: Theme, variant: ButtonVariant, pressed: boolean) {
  const c = theme.colors;
  switch (variant) {
    case 'primary':
      return {
        backgroundColor: pressed ? c.accent.dim : c.accent.base,
        borderColor: 'transparent',
        label: 'inverse' as TextColor,
        spinner: c.accent.contrast,
      };
    case 'secondary':
      return {
        backgroundColor: pressed ? c.bg.pressed : c.bg.raised,
        borderColor: c.border.strong,
        label: 'primary' as TextColor,
        spinner: c.text.accent,
      };
    case 'ghost':
      return {
        backgroundColor: pressed ? c.bg.overlay : 'transparent',
        borderColor: 'transparent',
        label: 'accent' as TextColor,
        spinner: c.text.accent,
      };
    case 'danger':
      return {
        backgroundColor: withAlpha(c.status.danger, pressed ? 0.24 : 0.14),
        borderColor: withAlpha(c.status.danger, 0.5),
        label: 'danger' as TextColor,
        spinner: c.status.danger,
      };
  }
}

export function Button({
  title,
  onPress,
  variant = 'primary',
  size = 'md',
  loading = false,
  disabled = false,
  fullWidth = false,
  leftIcon,
  rightIcon,
  style,
  accessibilityLabel,
  testID,
}: ButtonProps) {
  const theme = useTheme();
  const isDisabled = disabled || loading;

  return (
    <Pressable
      onPress={onPress}
      disabled={isDisabled}
      accessibilityRole="button"
      accessibilityState={{ disabled: isDisabled, busy: loading }}
      accessibilityLabel={accessibilityLabel ?? title}
      hitSlop={size === 'sm' ? theme.hitSlop : undefined}
      testID={testID}
      style={({ pressed }) => {
        const s = surfaceFor(theme, variant, pressed);
        return [
          styles.base,
          {
            minHeight: HEIGHT[size],
            paddingHorizontal: size === 'sm' ? theme.spacing.md : theme.spacing['2xl'],
            borderRadius: theme.radius.pill,
            borderWidth: theme.borderWidth.thin,
            backgroundColor: s.backgroundColor,
            borderColor: s.borderColor,
          },
          variant === 'primary' && !isDisabled ? theme.shadow.glow : null,
          fullWidth ? styles.fullWidth : null,
          isDisabled ? styles.disabled : null,
          style,
        ];
      }}
    >
      {({ pressed }) => {
        const s = surfaceFor(theme, variant, pressed);
        if (loading) {
          return <ActivityIndicator color={s.spinner} />;
        }
        return (
          <View style={styles.content}>
            {leftIcon ? <View style={styles.icon}>{leftIcon}</View> : null}
            <Text variant={size === 'sm' ? 'label' : 'subheading'} color={s.label}>
              {title}
            </Text>
            {rightIcon ? <View style={styles.icon}>{rightIcon}</View> : null}
          </View>
        );
      }}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  base: { alignItems: 'center', justifyContent: 'center', alignSelf: 'flex-start' },
  fullWidth: { alignSelf: 'stretch', width: '100%' },
  disabled: { opacity: 0.45 },
  content: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center' },
  icon: { marginHorizontal: 6 },
});
