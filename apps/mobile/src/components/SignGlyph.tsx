/**
 * SignGlyph — renders the Unicode glyph for a zodiac sign the engine reported
 * (by number, English, or Sanskrit name). The glyph uses the system font, not
 * the app's display face, because the custom faces don't include the
 * astrological symbols (U+2648…U+2653). Unknown values degrade to a faint star.
 */
import React from 'react';
import { StyleSheet, Text as RNText, View, type StyleProp, type ViewStyle } from 'react-native';
import { useTheme } from '@/theme';
import { withAlpha } from '@/utils/color';
import { resolveSign } from '@/utils/zodiac';

export interface SignGlyphProps {
  sign: string | number | null | undefined;
  /** Glyph font size. Defaults to 32. */
  size?: number;
  /** Glyph color. Defaults to the luminous ascendant gold. */
  color?: string;
  /** Wrap the glyph in a circular medallion. */
  ring?: boolean;
  style?: StyleProp<ViewStyle>;
}

export function SignGlyph({ sign, size = 32, color, ring = false, style }: SignGlyphProps) {
  const theme = useTheme();
  const resolved = resolveSign(sign);
  const glyphColor = color ?? theme.colors.chart.ascendant;
  const glyph = resolved?.glyph ?? '✦';
  const isFallback = !resolved;

  const glyphNode = (
    <RNText
      allowFontScaling
      accessibilityLabel={resolved ? resolved.english : undefined}
      style={{
        fontSize: size,
        lineHeight: size * 1.1,
        color: isFallback ? theme.colors.star.faint : glyphColor,
        textAlign: 'center',
      }}
    >
      {glyph}
    </RNText>
  );

  if (!ring) {
    return <View style={style}>{glyphNode}</View>;
  }

  const diameter = size * 1.8;
  return (
    <View
      style={[
        styles.ring,
        {
          width: diameter,
          height: diameter,
          borderRadius: diameter / 2,
          borderColor: withAlpha(glyphColor, 0.4),
          backgroundColor: withAlpha(glyphColor, 0.1),
          borderWidth: theme.borderWidth.thin,
        },
        style,
      ]}
    >
      {glyphNode}
    </View>
  );
}

const styles = StyleSheet.create({
  ring: { alignItems: 'center', justifyContent: 'center' },
});
