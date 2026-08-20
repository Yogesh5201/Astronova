/**
 * SegmentedControl — a compact single-choice control for small option sets
 * (e.g. how precisely a birth time is known). Generic over the value type.
 */
import React from 'react';
import { Pressable, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';
import { Text } from './Text';

export interface SegmentOption<T extends string> {
  label: string;
  value: T;
}

export interface SegmentedControlProps<T extends string> {
  options: ReadonlyArray<SegmentOption<T>>;
  value: T;
  onChange: (value: T) => void;
  label?: string;
  style?: StyleProp<ViewStyle>;
}

export function SegmentedControl<T extends string>({
  options,
  value,
  onChange,
  label,
  style,
}: SegmentedControlProps<T>) {
  const theme = useTheme();

  return (
    <View style={style}>
      {label ? (
        <Text variant="label" color="secondary" style={styles.label}>
          {label}
        </Text>
      ) : null}
      <View
        style={[
          styles.track,
          {
            backgroundColor: theme.colors.bg.sunken,
            borderColor: theme.colors.border.default,
            borderWidth: theme.borderWidth.thin,
            borderRadius: theme.radius.pill,
          },
        ]}
      >
        {options.map((opt) => {
          const selected = opt.value === value;
          return (
            <Pressable
              key={opt.value}
              onPress={() => onChange(opt.value)}
              accessibilityRole="button"
              accessibilityState={{ selected }}
              style={[
                styles.segment,
                { borderRadius: theme.radius.pill },
                selected
                  ? {
                      backgroundColor: withAlpha(theme.colors.accent.base, 0.18),
                      borderColor: withAlpha(theme.colors.accent.base, 0.5),
                      borderWidth: theme.borderWidth.thin,
                    }
                  : null,
              ]}
            >
              <Text
                variant="label"
                color={selected ? 'accent' : 'secondary'}
                numberOfLines={1}
              >
                {opt.label}
              </Text>
            </Pressable>
          );
        })}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  label: { marginBottom: 6 },
  track: { flexDirection: 'row', padding: 3, gap: 3 },
  segment: { flex: 1, alignItems: 'center', justifyContent: 'center', paddingVertical: 9 },
});
