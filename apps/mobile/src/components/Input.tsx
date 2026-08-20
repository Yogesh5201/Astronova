/**
 * Input — a labeled text field with focus ring, hint, and error states.
 * Forwards its ref to the underlying TextInput so forms can move focus between
 * fields. Error text speaks in the interface's voice (what to fix), not an
 * apology.
 */
import React, { forwardRef, useState } from 'react';
import {
  StyleSheet,
  TextInput,
  View,
  type StyleProp,
  type TextInputProps,
  type ViewStyle,
} from 'react-native';
import { useTheme } from '@/theme';
import { Text } from './Text';

export interface InputProps extends Omit<TextInputProps, 'style'> {
  label?: string;
  hint?: string;
  error?: string | null;
  required?: boolean;
  leftAdornment?: React.ReactNode;
  rightAdornment?: React.ReactNode;
  containerStyle?: StyleProp<ViewStyle>;
  inputStyle?: TextInputProps['style'];
}

export const Input = forwardRef<TextInput, InputProps>(function Input(
  {
    label,
    hint,
    error,
    required,
    leftAdornment,
    rightAdornment,
    containerStyle,
    inputStyle,
    onFocus,
    onBlur,
    editable = true,
    ...rest
  },
  ref,
) {
  const theme = useTheme();
  const [focused, setFocused] = useState(false);
  const hasError = Boolean(error);

  const borderColor = hasError
    ? theme.colors.status.danger
    : focused
      ? theme.colors.border.focus
      : theme.colors.border.default;

  return (
    <View style={[styles.container, containerStyle]}>
      {label ? (
        <Text variant="label" color="secondary" style={styles.label}>
          {label}
          {required ? <Text variant="label" color="danger"> *</Text> : null}
        </Text>
      ) : null}

      <View
        style={[
          styles.field,
          {
            backgroundColor: theme.colors.bg.sunken,
            borderColor,
            borderWidth: theme.borderWidth.thin,
            borderRadius: theme.radius.md,
            paddingHorizontal: theme.spacing.lg,
            opacity: editable ? 1 : 0.6,
          },
        ]}
      >
        {leftAdornment ? <View style={styles.adornment}>{leftAdornment}</View> : null}
        <TextInput
          ref={ref}
          editable={editable}
          placeholderTextColor={theme.colors.text.tertiary}
          selectionColor={theme.colors.accent.base}
          onFocus={(e) => {
            setFocused(true);
            onFocus?.(e);
          }}
          onBlur={(e) => {
            setFocused(false);
            onBlur?.(e);
          }}
          style={[
            styles.input,
            theme.typography.body,
            { color: theme.colors.text.primary },
            inputStyle,
          ]}
          {...rest}
        />
        {rightAdornment ? <View style={styles.adornment}>{rightAdornment}</View> : null}
      </View>

      {hasError ? (
        <Text variant="caption" color="danger" style={styles.help}>
          {error}
        </Text>
      ) : hint ? (
        <Text variant="caption" color="tertiary" style={styles.help}>
          {hint}
        </Text>
      ) : null}
    </View>
  );
});

const styles = StyleSheet.create({
  container: { width: '100%' },
  label: { marginBottom: 6 },
  field: { flexDirection: 'row', alignItems: 'center', minHeight: 48 },
  input: { flex: 1, paddingVertical: 12 },
  adornment: { justifyContent: 'center' },
  help: { marginTop: 6 },
});
