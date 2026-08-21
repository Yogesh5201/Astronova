import React, { useState } from 'react';
import { View, StyleSheet, ScrollView } from 'react-native';
import { Screen, Text, Button, Card, SignGlyph } from '@/components';
import { useCharts } from '@/stores';
import { useTheme } from '@/theme';

export default function CompatibilityScreen() {
  const theme = useTheme();
  const { summaries } = useCharts();
  const [profileA, setProfileA] = useState<string | null>(null);
  const [profileB, setProfileB] = useState<string | null>(null);

  if (summaries.length < 2) {
    return (
      <Screen>
        <Text variant="displayLg" style={styles.title}>Compatibility</Text>
        <Text variant="body" color="secondary" style={{ marginTop: 16 }}>
          You need at least two saved charts to check compatibility. Please create another profile.
        </Text>
      </Screen>
    );
  }

  return (
    <Screen scroll>
      <Text variant="overline" color="accent">Astrova Matching</Text>
      <Text variant="displayLg" style={styles.title}>Guna Milan</Text>
      <Text variant="body" color="secondary" style={styles.subtitle}>
        Compare two charts using the traditional 36-point Ashtakoota system based on Moon nakshatras.
      </Text>

      <Card padded style={styles.selectorCard}>
        <Text variant="label" color="tertiary">Person A</Text>
        {summaries.map(s => (
          <Button 
            key={s.id} 
            title={s.profileName} 
            variant={profileA === s.id ? 'primary' : 'secondary'} 
            onPress={() => setProfileA(s.id)}
            style={styles.button}
          />
        ))}
      </Card>

      <Card padded style={styles.selectorCard}>
        <Text variant="label" color="tertiary">Person B</Text>
        {summaries.map(s => (
          <Button 
            key={s.id} 
            title={s.profileName} 
            variant={profileB === s.id ? 'primary' : 'secondary'} 
            onPress={() => setProfileB(s.id)}
            style={styles.button}
          />
        ))}
      </Card>

      <Button 
        title="Check Compatibility" 
        disabled={!profileA || !profileB || profileA === profileB} 
        onPress={() => {
          // Future integration: fetch full reports for A and B,
          // then pass them to the compatibility engine API/logic.
          alert("Integration pending with engine!");
        }}
        style={{ marginTop: 24 }}
      />
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { marginTop: 4 },
  subtitle: { marginTop: 8, marginBottom: 24 },
  selectorCard: { marginBottom: 16 },
  button: { marginTop: 8 },
});
