/**
 * Tab layout — the two top-level destinations: saved Charts and Settings.
 *
 * Icons are simple Unicode glyphs rendered in the system font, so the app pulls
 * in no icon-font dependency. Each tab screen paints its own celestial
 * background via <Screen>, so the navigator header is hidden here.
 */
import React from 'react';
import { Text as RNText } from 'react-native';
import { Tabs } from 'expo-router';
import { useTheme } from '@/theme';

function TabGlyph({ glyph, color }: { glyph: string; color: string }) {
  return <RNText style={{ fontSize: 20, color }}>{glyph}</RNText>;
}

export default function TabsLayout() {
  const theme = useTheme();
  return (
    <Tabs
      screenOptions={{
        headerShown: false,
        tabBarActiveTintColor: theme.colors.accent.base,
        tabBarInactiveTintColor: theme.colors.text.tertiary,
        tabBarStyle: {
          backgroundColor: theme.colors.bg.sunken,
          borderTopColor: theme.colors.border.default,
          borderTopWidth: theme.borderWidth.hairline,
        },
        tabBarLabelStyle: {
          fontFamily: theme.typography.label.fontFamily,
          fontSize: 11,
        },
      }}
    >
      <Tabs.Screen
        name="index"
        options={{
          title: 'Charts',
          tabBarIcon: ({ color }) => <TabGlyph glyph="✦" color={color} />,
        }}
      />
      <Tabs.Screen
        name="ask"
        options={{
          title: 'Ask',
          tabBarIcon: ({ color }) => <TabGlyph glyph="✧" color={color} />,
        }}
      />
      <Tabs.Screen
        name="settings"
        options={{
          title: 'Settings',
          tabBarIcon: ({ color }) => <TabGlyph glyph="☰" color={color} />,
        }}
      />
    </Tabs>
  );
}
