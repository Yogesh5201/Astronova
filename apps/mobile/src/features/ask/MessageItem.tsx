/**
 * MessageItem — one turn in an Ask Astrova thread.
 *
 *   • user turns      → a right-aligned accent-tinted bubble (their question)
 *   • assistant turns → a left-aligned card rendering the grounded AnswerView
 *
 * Assistant turns carry the full {@link AstrologyAnswer} that was persisted, so
 * a reopened thread re-renders faithfully offline. A defensive text fallback
 * covers the (shouldn't-happen) case of an assistant turn without a stored
 * answer.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Text } from '@/components';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';
import type { Message } from '@/models';
import { AnswerView } from './AnswerView';

export interface MessageItemProps {
  message: Message;
}

export function MessageItem({ message }: MessageItemProps) {
  const theme = useTheme();

  if (message.role === 'user') {
    return (
      <View style={styles.userRow}>
        <View
          style={[
            styles.userBubble,
            {
              backgroundColor: withAlpha(theme.colors.accent.base, 0.14),
              borderColor: withAlpha(theme.colors.accent.base, 0.3),
              borderRadius: theme.radius.lg,
            },
          ]}
        >
          <Text variant="body">{message.text}</Text>
        </View>
      </View>
    );
  }

  return (
    <View style={styles.assistantRow}>
      <Card style={styles.assistantCard}>
        {message.answer ? (
          <AnswerView answer={message.answer} />
        ) : (
          <Text variant="body" color="secondary">
            {message.text}
          </Text>
        )}
      </Card>
    </View>
  );
}

const styles = StyleSheet.create({
  userRow: { alignItems: 'flex-end', marginTop: 16 },
  userBubble: {
    maxWidth: '86%',
    borderWidth: 1,
    paddingHorizontal: 16,
    paddingVertical: 12,
  },
  assistantRow: { marginTop: 12 },
  assistantCard: { width: '100%' },
});
