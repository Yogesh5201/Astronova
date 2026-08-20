/**
 * ListRow — a tappable row with optional leading/trailing content. Used for the
 * saved-charts list and settings. Keeps a 44pt minimum height for touch.
 */
import React from 'react';
import {
  Pressable,
  StyleSheet,
  Text as RNText,
  View,
  type StyleProp,
  type ViewStyle,
} from 'react-native';
import { useTheme } from '@/theme';
import { Text } from './Text';

export interface ListRowProps {
  title: string;
  subtitle?: string;
  left?: React.ReactNode;
  right?: React.ReactNode;
  onPress?: () => void;
  onLongPress?: () => void;
  showChevron?: boolean;
  /** Hide the bottom hairline (e.g. last row in a group). */
  divider?: boolean;
  style?: StyleProp<ViewStyle>;
  accessibilityLabel?: string;
  testID?: string;
}

export function ListRow({
  title,
  subtitle,
  left,
  right,
  onPress,
  onLongPress,
  showChevron = false,
  divider = true,
  style,
  accessibilityLabel,
  testID,
}: ListRowProps) {
  const theme = useTheme();

  const trailing =
    right ??
    (showChevron ? (
      <RNText style={{ fontSize: 22, color: theme.colors.text.tertiary }}>›</RNText>
    ) : null);

  return (
    <Pressable
      onPress={onPress}
      onLongPress={onLongPress}
      disabled={!onPress && !onLongPress}
      accessibilityRole={onPress ? 'button' : undefined}
      accessibilityLabel={accessibilityLabel ?? title}
      testID={testID}
      style={({ pressed }) => [
        styles.row,
        {
          minHeight: theme.minTouchTarget,
          paddingVertical: theme.spacing.md,
          borderBottomWidth: divider ? theme.borderWidth.hairline : 0,
          borderBottomColor: theme.colors.border.default,
          backgroundColor: pressed ? theme.colors.bg.pressed : 'transparent',
        },
        style,
      ]}
    >
      {left ? <View style={styles.left}>{left}</View> : null}
      <View style={styles.center}>
        <Text variant="bodyStrong" numberOfLines={1}>
          {title}
        </Text>
        {subtitle ? (
          <Text variant="caption" color="secondary" numberOfLines={1} style={styles.subtitle}>
            {subtitle}
          </Text>
        ) : null}
      </View>
      {trailing ? <View style={styles.right}>{trailing}</View> : null}
    </Pressable>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', paddingHorizontal: 2 },
  left: { marginRight: 14 },
  center: { flex: 1 },
  subtitle: { marginTop: 2 },
  right: { marginLeft: 12 },
});
