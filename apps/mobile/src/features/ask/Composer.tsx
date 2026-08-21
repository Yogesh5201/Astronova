/**
 * Composer — the fixed input footer for an Ask Astrova thread.
 *
 * A multiline field plus a Send button, sitting above the keyboard and the home
 * indicator. It's a controlled component: the thread screen owns the draft text
 * (so it can clear it after sending and drive it from tapped follow-ups), and
 * `sending` shows progress while the offline interpreter composes the answer.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Button, Input } from '@/components';
import { useTheme } from '@/theme';

export interface ComposerProps {
  value: string;
  onChangeText: (text: string) => void;
  onSend: () => void;
  /** Answer in flight — disables Send and shows a spinner. */
  sending?: boolean;
  /** Hard-disable the field (e.g. while the thread is still loading). */
  disabled?: boolean;
  placeholder?: string;
}

export function Composer({
  value,
  onChangeText,
  onSend,
  sending = false,
  disabled = false,
  placeholder,
}: ComposerProps) {
  const theme = useTheme();
  const insets = useSafeAreaInsets();
  const canSend = value.trim().length > 0 && !disabled && !sending;

  return (
    <View
      style={[
        styles.bar,
        {
          backgroundColor: theme.colors.bg.sunken,
          borderTopColor: theme.colors.border.default,
          borderTopWidth: theme.borderWidth.hairline,
          paddingBottom: Math.max(insets.bottom, 10),
        },
      ]}
    >
      <View style={styles.row}>
        <Input
          value={value}
          onChangeText={onChangeText}
          placeholder={placeholder ?? 'Ask about your chart…'}
          editable={!disabled}
          multiline
          containerStyle={styles.input}
          inputStyle={styles.inputText}
        />
        <Button title="Send" onPress={onSend} disabled={!canSend} loading={sending} />
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  bar: { paddingHorizontal: 16, paddingTop: 10 },
  row: { flexDirection: 'row', alignItems: 'flex-end' },
  input: { flex: 1, marginRight: 10 },
  inputText: { maxHeight: 120, textAlignVertical: 'top' },
});
