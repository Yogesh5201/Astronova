/**
 * Settings — how calculation happens and where data lives.
 *
 * This screen adapts to the build's calculation source (useApi().kind):
 *   • on-device  → fully offline (Chaquopy + Swiss Ephemeris). There is NO
 *                  server, so the API-server section is hidden entirely and the
 *                  screen states plainly that everything runs on the device.
 *   • http       → the stateless Astrova server does the math; the user may need
 *                  to point the app at their machine's LAN address, so the
 *                  API-server section (URL field, Test, Save/Reset) is shown.
 *
 * Everything else is informational. No account, no cloud database, ever.
 */
import React, { useEffect, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import {
  Screen,
  Text,
  Input,
  Button,
  Card,
  Badge,
  Divider,
} from '@/components';
import { useTheme } from '@/theme';
import { usePreferences } from '@/stores';
import {
  createApiClient,
  isApiError,
  isPlausibleBaseUrl,
  configuredBaseUrl,
  useApi,
} from '@/api';

type TestState =
  | { status: 'idle' }
  | { status: 'testing' }
  | { status: 'ok'; detail: string }
  | { status: 'fail'; detail: string };

export default function SettingsScreen() {
  const theme = useTheme();
  const api = useApi();
  // Fully-offline build: calculation happens on the device, so there is no
  // server to configure and the whole API-server section is irrelevant.
  const isOnDevice = api.kind === 'on-device';

  const { preferences, ready, effectiveApiBaseUrl, setApiBaseUrl } = usePreferences();

  const [urlText, setUrlText] = useState('');
  const [savedFlash, setSavedFlash] = useState(false);
  const [test, setTest] = useState<TestState>({ status: 'idle' });

  // Seed the field from the saved override once preferences have loaded.
  useEffect(() => {
    if (ready) setUrlText(preferences.apiBaseUrl ?? '');
  }, [ready, preferences.apiBaseUrl]);

  const usingDefault = preferences.apiBaseUrl === null;
  const trimmed = urlText.trim();
  const invalid = trimmed.length > 0 && !isPlausibleBaseUrl(trimmed);

  const onSave = async () => {
    await setApiBaseUrl(trimmed.length > 0 ? trimmed : null);
    setTest({ status: 'idle' });
    setSavedFlash(true);
    setTimeout(() => setSavedFlash(false), 1800);
  };

  const onReset = async () => {
    await setApiBaseUrl(null);
    setUrlText('');
    setTest({ status: 'idle' });
  };

  const onTest = async () => {
    const target = trimmed.length > 0 ? trimmed : effectiveApiBaseUrl;
    setTest({ status: 'testing' });
    try {
      const client = createApiClient({ baseUrl: target, timeoutMs: 8000 });
      const health = await client.getHealth();
      setTest({ status: 'ok', detail: `Reached ${target} — status “${health.status}”.` });
    } catch (e) {
      const detail = isApiError(e) ? e.describe().message : 'Could not reach the server.';
      setTest({ status: 'fail', detail });
    }
  };

  return (
    <Screen scroll>
      <Text variant="overline" color="accent">
        Astrova
      </Text>
      <Text variant="displayLg" style={styles.title}>
        Settings
      </Text>

      {/* Calculation source — shown for every build so it's always clear where
          the numbers come from. */}
      <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
        Calculation
      </Text>
      <Card padded>
        <View style={styles.currentRow}>
          <Text variant="caption" color="tertiary">
            Engine
          </Text>
          <Badge
            tone={isOnDevice ? 'accent' : 'neutral'}
            label={isOnDevice ? 'On this device' : 'Astrova server'}
          />
        </View>
        <Text variant="body" color="secondary" style={styles.paragraph}>
          {isOnDevice
            ? 'Charts are calculated entirely on this device with the Swiss Ephemeris. Astrova makes no network calls and needs no server — it works in airplane mode.'
            : 'Charts are calculated by the stateless Astrova server: it computes a chart and responds, storing nothing.'}
        </Text>
      </Card>

      {/* API server — only relevant when calculation is networked. A fully
          offline build has no server, so this whole section is hidden. */}
      {!isOnDevice ? (
        <>
          <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
            API server
          </Text>
          <Card padded>
            <View style={styles.currentRow}>
              <Text variant="caption" color="tertiary">
                Currently using
              </Text>
              <Badge tone={usingDefault ? 'neutral' : 'accent'} label={usingDefault ? 'Default' : 'Custom'} />
            </View>
            <Text variant="bodyStrong" style={styles.currentUrl} numberOfLines={1}>
              {effectiveApiBaseUrl}
            </Text>

            <Divider spacing="lg" />

            <Input
              label="API base URL"
              placeholder={configuredBaseUrl()}
              autoCapitalize="none"
              autoCorrect={false}
              keyboardType="url"
              value={urlText}
              onChangeText={(t) => {
                setUrlText(t);
                if (test.status !== 'idle') setTest({ status: 'idle' });
              }}
              error={invalid ? 'Enter a full URL, e.g. http://192.168.1.20:8000' : undefined}
              hint="Leave blank to use the app default. On a physical device, use your computer’s LAN address."
            />

            <View style={styles.buttonRow}>
              <Button
                title={savedFlash ? 'Saved ✓' : 'Save'}
                onPress={() => void onSave()}
                disabled={invalid}
                style={styles.flexButton}
              />
              <Button
                title="Test"
                variant="secondary"
                onPress={() => void onTest()}
                loading={test.status === 'testing'}
                disabled={invalid}
                style={styles.flexButton}
              />
            </View>
            {!usingDefault ? (
              <Button title="Reset to default" variant="ghost" size="sm" onPress={() => void onReset()} style={styles.reset} />
            ) : null}

            {test.status === 'ok' || test.status === 'fail' ? (
              <Text
                variant="caption"
                color={test.status === 'ok' ? 'success' : 'danger'}
                style={styles.testResult}
              >
                {test.detail}
              </Text>
            ) : null}
          </Card>
        </>
      ) : null}

      <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
        Your data
      </Text>
      <Card padded>
        <Text variant="body" color="secondary">
          Profiles, charts, and reports are stored only on this device. Astrova has no account and
          no cloud database — nothing is uploaded.
        </Text>
        <Text variant="body" color="secondary" style={styles.paragraph}>
          {isOnDevice
            ? 'No server is ever contacted — calculation included. Everything happens on this device.'
            : 'The server is contacted solely to calculate a chart. It is stateless: it computes and responds, storing nothing.'}
        </Text>
      </Card>

      <Text variant="caption" color="tertiary" align="center" style={styles.version}>
        {isOnDevice ? 'Astrova · fully offline' : 'Astrova · local-first'}
      </Text>
    </Screen>
  );
}

const styles = StyleSheet.create({
  title: { marginTop: 4, marginBottom: 24 },
  sectionHeading: { marginTop: 24, marginBottom: 8 },
  currentRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  currentUrl: { marginTop: 6 },
  buttonRow: { flexDirection: 'row', marginTop: 16, marginHorizontal: -6 },
  flexButton: { flex: 1, marginHorizontal: 6 },
  reset: { marginTop: 12, alignSelf: 'flex-start' },
  testResult: { marginTop: 14 },
  paragraph: { marginTop: 12 },
  version: { marginTop: 32 },
});
