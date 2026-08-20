/**
 * State views for the three moments every data screen has: loading, empty, and
 * error. Following good interface writing, the empty state invites an action
 * and the error state explains what to do next rather than apologizing.
 */
import React from 'react';
import { ActivityIndicator, StyleSheet, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme } from '@/theme';
import { Text } from './Text';
import { Button } from './Button';

function Centered({ children, style }: { children: React.ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[styles.centered, style]}>{children}</View>;
}

export interface LoadingStateProps {
  label?: string;
  style?: StyleProp<ViewStyle>;
}

export function LoadingState({ label, style }: LoadingStateProps) {
  const theme = useTheme();
  return (
    <Centered style={style}>
      <ActivityIndicator size="large" color={theme.colors.accent.base} />
      {label ? (
        <Text variant="body" color="secondary" align="center" style={styles.gap}>
          {label}
        </Text>
      ) : null}
    </Centered>
  );
}

export interface EmptyStateProps {
  title: string;
  message?: string;
  /** Leading visual (e.g. a glyph). Optional. */
  icon?: React.ReactNode;
  actionLabel?: string;
  onAction?: () => void;
  style?: StyleProp<ViewStyle>;
}

export function EmptyState({ title, message, icon, actionLabel, onAction, style }: EmptyStateProps) {
  return (
    <Centered style={style}>
      {icon ? <View style={styles.icon}>{icon}</View> : null}
      <Text variant="heading" align="center">
        {title}
      </Text>
      {message ? (
        <Text variant="body" color="secondary" align="center" style={styles.gap}>
          {message}
        </Text>
      ) : null}
      {actionLabel && onAction ? (
        <Button title={actionLabel} onPress={onAction} style={styles.action} />
      ) : null}
    </Centered>
  );
}

export interface ErrorStateProps {
  title?: string;
  message: string;
  retryLabel?: string;
  onRetry?: () => void;
  style?: StyleProp<ViewStyle>;
}

export function ErrorState({
  title = 'Something went wrong',
  message,
  retryLabel = 'Try again',
  onRetry,
  style,
}: ErrorStateProps) {
  return (
    <Centered style={style}>
      <Text variant="heading" color="danger" align="center">
        {title}
      </Text>
      <Text variant="body" color="secondary" align="center" style={styles.gap}>
        {message}
      </Text>
      {onRetry ? (
        <Button title={retryLabel} variant="secondary" onPress={onRetry} style={styles.action} />
      ) : null}
    </Centered>
  );
}

const styles = StyleSheet.create({
  centered: { flex: 1, alignItems: 'center', justifyContent: 'center', padding: 24 },
  gap: { marginTop: 8, maxWidth: 320 },
  icon: { marginBottom: 12 },
  action: { marginTop: 20, alignSelf: 'center' },
});
