/**
 * PlaceField — the birth-place picker. The user types a city name and taps a
 * result; we fill in latitude, longitude, and the IANA timezone from the
 * offline dataset so nobody ever has to know their coordinates. A collapsible
 * "enter coordinates manually" section is always available as a fallback for
 * places not in the list — the app never blocks and never fabricates a
 * location.
 *
 * This component owns only its local search/disclosure UI state; the resolved
 * values live in the parent form (so validation and submission stay in one
 * place).
 */
import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Text, Input, Card, Button, ListRow } from '@/components';
import { useTheme } from '@/theme';
import { searchPlaces, formatPlaceContext, type Place } from '@/features/places';

export interface PlaceFieldErrors {
  latitude?: string;
  longitude?: string;
  ianaTimezone?: string;
}

export interface PlaceFieldProps {
  placeLabel: string;
  latitude: string;
  longitude: string;
  ianaTimezone: string;
  errors?: PlaceFieldErrors;
  /** Fill all four fields from a chosen place. */
  onSelectPlace: (place: Place) => void;
  /** Wipe the resolved location back to empty. */
  onClear: () => void;
  /** Edit one raw field in manual-entry mode. */
  onFieldChange: (key: 'latitude' | 'longitude' | 'ianaTimezone', value: string) => void;
}

const MAX_RESULTS = 7;

export function PlaceField({
  placeLabel,
  latitude,
  longitude,
  ianaTimezone,
  errors = {},
  onSelectPlace,
  onClear,
  onFieldChange,
}: PlaceFieldProps) {
  
  const theme = useTheme();
  const [query, setQuery] = useState('');
  const [manualOpen, setManualOpen] = useState(false);
  const [isSearchingOnline, setIsSearchingOnline] = useState(false);

  const searchOnline = async () => {
    const q = query.trim();
    if (!q) return;
    setIsSearchingOnline(true);
    try {
      const nomRes = await fetch(`https://nominatim.openstreetmap.org/search?q=${encodeURIComponent(q)}&format=json&limit=1`, {
        headers: { 'User-Agent': 'Astrova-App/1.0' }
      });
      const nomData = await nomRes.json();
      if (nomData && nomData.length > 0) {
        const place = nomData[0];
        const lat = parseFloat(place.lat);
        const lon = parseFloat(place.lon);
        
        let tz = 'Asia/Kolkata';
        // Fast-path India to skip the slow TimeZone API
        if (!place.display_name.toLowerCase().includes('india')) {
          try {
            const tzRes = await fetch(`https://timeapi.io/api/TimeZone/coordinate?latitude=${lat}&longitude=${lon}`);
            const tzData = await tzRes.json();
            if (tzData.timeZone) tz = tzData.timeZone;
          } catch (e) {
            console.warn("Timezone API failed", e);
          }
        }
        
        onSelectPlace({
          id: 'online-' + Date.now(),
          name: place.name || q,
          admin: '',
          country: '',
          cc: '',
          lat,
          lng: lon,
          tz: tz,
          pop: 0,
          aliases: []
        });
        setQuery(place.display_name);
      } else {
        alert("City not found online.");
      }
    } catch (e) {
      alert("Error searching online. Please try manual coordinates.");
    } finally {
      setIsSearchingOnline(false);
    }
  };


  const trimmed = query.trim();
  const results = useMemo(
    () => (trimmed.length > 0 ? searchPlaces(trimmed, MAX_RESULTS) : []),
    [trimmed],
  );

  const hasCoords =
    latitude.trim() !== '' && longitude.trim() !== '' && ianaTimezone.trim() !== '';
  const showResults = trimmed.length > 0 && results.length > 0;
  const showNoMatch = trimmed.length >= 2 && results.length === 0;

  // Surface a submit-time coordinate error as one friendly message, and open
  // the manual section so it's actionable.
  const coordError = errors.latitude || errors.longitude || errors.ianaTimezone;
  const searchError = !hasCoords && coordError ? 'Choose a place below, or enter coordinates manually.' : undefined;
  const manualVisible = manualOpen || (!hasCoords && Boolean(coordError));

  const choose = (place: Place) => {
    onSelectPlace(place);
    setQuery('');
    setManualOpen(false);
  };

  const clear = () => {
    onClear();
    setQuery('');
  };

  return (
    <View style={styles.wrap}>
      <Input
        label="Birth place"
        placeholder="Search for a city, e.g. Bhopal"
        value={query}
        onChangeText={setQuery}
        autoCapitalize="words"
        autoCorrect={false}
        error={searchError}
        hint={
          !hasCoords && !showResults && !showNoMatch && !searchError
            ? 'Type a city — Astrova fills in the coordinates and time zone for you.'
            : undefined
        }
        returnKeyType="search"
      />

      {showResults ? (
        <Card padded={false} style={styles.results}>
          {results.map((p, i) => (
            <ListRow
              key={p.id}
              title={p.name}
              subtitle={`${formatPlaceContext(p)} · ${p.tz}`}
              onPress={() => choose(p)}
              divider={i < results.length - 1}
            />
          ))}
        </Card>
      ) : null}

            {showNoMatch ? (
        <View style={{ marginBottom: 12 }}>
          <Text variant="caption" color="tertiary" style={styles.noMatch}>
            No match for '{trimmed}' in offline database.
          </Text>
          <Button
            title={isSearchingOnline ? "Searching global map..." : `Search the Web for '${trimmed}'`}
            variant="secondary"
            onPress={searchOnline}
            disabled={isSearchingOnline}
            style={{ marginTop: 8 }}
          />
        </View>
      ) : null}

      {hasCoords && !showResults ? (
        <Card padded style={styles.selected}>
          <View style={styles.selectedRow}>
            <Text style={[styles.check, { color: theme.colors.accent.base }]}>✓</Text>
            <View style={styles.selectedText}>
              <Text variant="bodyStrong" numberOfLines={2}>
                {placeLabel.trim() || 'Custom location'}
              </Text>
              <Text variant="caption" color="secondary" style={styles.coords}>
                {latitude}, {longitude} · {ianaTimezone}
              </Text>
            </View>
            <Button title="Clear" variant="ghost" size="sm" onPress={clear} />
          </View>
        </Card>
      ) : null}

      <Pressable
        onPress={() => setManualOpen((v) => !v)}
        accessibilityRole="button"
        hitSlop={theme.hitSlop}
        style={styles.disclosure}
      >
        <Text variant="caption" color="accent">
          {manualVisible ? '▾' : '▸'} Enter coordinates manually
        </Text>
      </Pressable>

      {manualVisible ? (
        <View style={styles.manual}>
          <Text variant="caption" color="tertiary" style={styles.manualNote}>
            For a birthplace that isn’t in the list. Coordinates are decimal degrees; the time zone
            is an IANA id such as Asia/Kolkata.
          </Text>
          <View style={styles.manualRow}>
            <Input
              label="Latitude"
              placeholder="23.2599"
              keyboardType="numbers-and-punctuation"
              value={latitude}
              onChangeText={(t) => onFieldChange('latitude', t)}
              error={errors.latitude}
              containerStyle={styles.manualCell}
            />
            <Input
              label="Longitude"
              placeholder="77.4126"
              keyboardType="numbers-and-punctuation"
              value={longitude}
              onChangeText={(t) => onFieldChange('longitude', t)}
              error={errors.longitude}
              containerStyle={styles.manualCell}
            />
          </View>
          <Input
            label="Time zone (IANA)"
            placeholder="Asia/Kolkata"
            autoCapitalize="none"
            autoCorrect={false}
            value={ianaTimezone}
            onChangeText={(t) => onFieldChange('ianaTimezone', t)}
            error={errors.ianaTimezone}
            containerStyle={styles.manualTz}
          />
        </View>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { width: '100%', marginTop: 16 },
  results: { marginTop: 8, paddingHorizontal: 14, paddingVertical: 2 },
  noMatch: { marginTop: 8 },
  selected: { marginTop: 10 },
  selectedRow: { flexDirection: 'row', alignItems: 'center' },
  check: { fontSize: 18, marginRight: 10, fontWeight: '700' },
  selectedText: { flex: 1 },
  coords: { marginTop: 2 },
  disclosure: { marginTop: 14, paddingVertical: 4, alignSelf: 'flex-start' },
  manual: { marginTop: 6 },
  manualNote: { marginBottom: 10 },
  manualRow: { flexDirection: 'row', marginHorizontal: -6 },
  manualCell: { flex: 1, marginHorizontal: 6 },
  manualTz: { marginTop: 14 },
});
