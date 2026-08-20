/**
 * Badge — a small pill for tags and markers (a sign name, a "retrograde" flag,
 * a status). Tone selects a semantic color; the fill is a translucent wash of
 * that color so badges sit quietly on the dark surface.
 */
import React from 'react';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme, type Theme } from '@/theme';
import { withAlpha } from '@/utils/color';
import { Text, type TextColor } from './Text';

export type BadgeTone =
  | 'neutral'
  | 'accent'
  | 'success'
  | 'warning'
  | 'danger'
  | 'info'
  | 'benefic'
  | 'malefic';

export interface BadgeProps {
  label: string;
  tone?: BadgeTone;
  size?: 'sm' | 'md';
  style?: StyleProp<ViewStyle>;
}

function toneColor(
  theme: Theme,
  tone: BadgeTone,
): { fg: string; text: TextColor | (string & {}) } {
  const c = theme.colors;
  switch (tone) {
    case 'accent':
      return { fg: c.accent.base, text: 'accent' };
    case 'success':
      return { fg: c.status.success, text: 'success' };
    case 'warning':
      return { fg: c.status.warning, text: 'warning' };
    case 'danger':
      return { fg: c.status.danger, text: 'danger' };
    case 'info':
      return { fg: c.status.info, text: 'info' };
    case 'benefic':
      return { fg: c.chart.benefic, text: c.chart.benefic };
    case 'malefic':
      return { fg: c.chart.malefic, text: c.chart.malefic };
    case 'neutral':
    default:
      return { fg: c.text.secondary, text: 'secondary' };
  }
}

export function Badge({ label, tone = 'neutral', size = 'sm', style }: BadgeProps) {
  const theme = useTheme();
  const { fg, text } = toneColor(theme, tone);
  const neutral = tone === 'neutral';

  return (
    <View
      style={[
        styles.badge,
        {
          backgroundColor: neutral ? theme.colors.bg.overlay : withAlpha(fg, 0.14),
          borderColor: neutral ? theme.colors.border.default : withAlpha(fg, 0.4),
          borderWidth: theme.borderWidth.thin,
          borderRadius: theme.radius.pill,
          paddingHorizontal: size === 'sm' ? 8 : 12,
          paddingVertical: size === 'sm' ? 2 : 4,
        },
        style,
      ]}
    >
      <Text variant={size === 'sm' ? 'caption' : 'label'} color={text} numberOfLines={1}>
        {label}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  badge: { alignSelf: 'flex-start', flexDirection: 'row', alignItems: 'center' },
});
