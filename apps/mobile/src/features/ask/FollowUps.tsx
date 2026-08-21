/**
 * FollowUps — tappable suggested next questions.
 *
 * These are *suggestions* the interpreter surfaced (each itself answerable
 * offline from the same grounded analyzers); the user can tap one or ignore
 * them and type anything. Rendered as soft pill chips in Astrova's own style —
 * deliberately not a fixed menu.
 */
import React from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Text } from '@/components';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';

export interface FollowUpsProps {
  items: string[];
  onPick: (question: string) => void;
  disabled?: boolean;
}

export function FollowUps({ items, onPick, disabled }: FollowUpsProps) {
  const theme = useTheme();
  if (items.length === 0) return null;

  return (
    <View style={styles.wrap}>
      <Text variant="overline" color="tertiary" style={styles.heading}>
        Explore further
      </Text>
      <View style={styles.chips}>
        {items.map((q) => (
          <Pressable
            key={q}
            onPress={() => onPick(q)}
            disabled={disabled}
            accessibilityRole="button"
            accessibilityLabel={q}
            style={({ pressed }) => [
              styles.chip,
              {
                backgroundColor: pressed ? theme.colors.bg.pressed : theme.colors.bg.raised,
                borderColor: withAlpha(theme.colors.accent.base, 0.35),
                borderRadius: theme.radius.pill,
                opacity: disabled ? 0.5 : 1,
              },
            ]}
          >
            <Text variant="caption" color="accent">
              {q}
            </Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { marginTop: 16 },
  heading: { marginBottom: 8 },
  chips: { flexDirection: 'row', flexWrap: 'wrap', marginHorizontal: -4 },
  chip: {
    borderWidth: 1,
    paddingHorizontal: 14,
    paddingVertical: 8,
    margin: 4,
  },
});
