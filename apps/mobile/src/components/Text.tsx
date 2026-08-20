/**
 * Text — the themed typography primitive. Every string in the app should be
 * rendered through this component so type presets and color roles stay
 * consistent and a future theme swap needs no screen changes.
 *
 *   <Text variant="heading">Saved charts</Text>
 *   <Text variant="caption" color="secondary">3 charts</Text>
 *   <Text color="danger">Couldn't reach the server.</Text>
 */
import React from 'react';
import { Text as RNText, type TextProps as RNTextProps, type TextStyle } from 'react-native';
import { useTheme } from '@/theme';
import type { TypographyPreset } from '@/theme';

/** Named color roles a Text can take (text roles + status colors). */
export type TextColor =
  | 'primary'
  | 'secondary'
  | 'tertiary'
  | 'disabled'
  | 'inverse'
  | 'accent'
  | 'success'
  | 'warning'
  | 'danger'
  | 'info';

export interface TextProps extends RNTextProps {
  /** Typography preset (size / family / spacing). Defaults to `body`. */
  variant?: TypographyPreset;
  /** Semantic color role, or a raw color string. Defaults to `primary`. */
  color?: TextColor | (string & {});
  align?: TextStyle['textAlign'];
  /** Convenience: dim the text to the secondary role. */
  muted?: boolean;
}

export function Text({
  variant = 'body',
  color = 'primary',
  align,
  muted,
  style,
  children,
  ...rest
}: TextProps) {
  const theme = useTheme();
  const preset = theme.typography[variant];

  const resolved = muted ? 'secondary' : color;
  const textRoles = theme.colors.text as Record<string, string | undefined>;
  const statusRoles = theme.colors.status as Record<string, string | undefined>;
  const resolvedColor =
    textRoles[resolved] ?? statusRoles[resolved] ?? String(resolved);

  return (
    <RNText
      {...rest}
      style={[preset, { color: resolvedColor }, align ? { textAlign: align } : null, style]}
    >
      {children}
    </RNText>
  );
}
