/**
 * Divider — a hairline separator. With a `label`, it becomes a centered
 * section break (line — label — line), handy between report sections.
 */
import React from 'react';
import { StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme, type Spacing } from '@/theme';
import { Text } from './Text';

export interface DividerProps {
  /** Vertical margin above/below. Defaults to `lg`. Use `none` to hug. */
  spacing?: Spacing;
  label?: string;
  style?: StyleProp<ViewStyle>;
}

export function Divider({ spacing = 'lg', label, style }: DividerProps) {
  const theme = useTheme();
  const marginVertical = theme.spacing[spacing];
  const line = {
    flex: 1,
    height: theme.borderWidth.hairline,
    backgroundColor: theme.colors.border.default,
  };

  if (label) {
    return (
      <View style={[styles.labelled, { marginVertical }, style]}>
        <View style={line} />
        <Text variant="overline" color="tertiary" style={styles.labelText}>
          {label}
        </Text>
        <View style={line} />
      </View>
    );
  }

  return <View style={[line, { marginVertical }, style]} />;
}

const styles = StyleSheet.create({
  labelled: { flexDirection: 'row', alignItems: 'center' },
  labelText: { marginHorizontal: 12 },
});
