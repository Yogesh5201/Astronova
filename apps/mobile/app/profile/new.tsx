/**
 * New chart — capture birth details, calculate, and save the result locally.
 *
 * Validation runs on-device first (instant feedback). Calculation goes through
 * whichever engine the app is configured with — the embedded on-device engine
 * on offline builds, or the stateless API otherwise; either way the profile +
 * report are persisted locally and we jump straight to the saved chart.
 *
 * Birth place is resolved from an offline city dataset (see PlaceField), so the
 * user never has to type latitude, longitude, or a timezone by hand. Nothing
 * astrological is computed on this screen.
 */
import React, { useCallback, useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import { useRouter } from 'expo-router';
import {
  Screen,
  Text,
  Input,
  Button,
  SegmentedControl,
  Card,
  type SegmentOption,
} from '@/components';
import { useTheme } from '@/theme';
import { isApiError } from '@/api';
import { useCreateChart } from '@/features/chart';
import { PlaceField, formatPlaceLabel, type Place } from '@/features/places';
import { validateBirthForm, type BirthFormValues, type BirthFieldError } from '@/utils/validation';
import type { TimeAccuracy } from '@/contract';

const EMPTY_FORM: BirthFormValues = {
  year: '',
  month: '',
  day: '',
  hour: '',
  minute: '',
  latitude: '',
  longitude: '',
  ianaTimezone: '',
  placeLabel: '',
  timeAccuracy: 'exact',
};

const ACCURACY_OPTIONS: SegmentOption<TimeAccuracy>[] = [
  { label: 'Exact', value: 'exact' },
  { label: 'Approx.', value: 'approximate' },
  { label: 'Unknown', value: 'unknown' },
];

export default function NewChartScreen() {
  const theme = useTheme();
  const router = useRouter();
  const { submit, submitting, error, reset } = useCreateChart();

  const [name, setName] = useState('');
  const [nameError, setNameError] = useState<string | undefined>(undefined);
  const [form, setForm] = useState<BirthFormValues>(EMPTY_FORM);
  const [errors, setErrors] = useState<BirthFieldError>({});

  const setField = useCallback(
    <K extends keyof BirthFormValues>(key: K, value: BirthFormValues[K]) => {
      setForm((prev) => ({ ...prev, [key]: value }));
      // Clear that field's error + any prior submit error as the user edits.
      setErrors((prev) => (prev[key] ? { ...prev, [key]: undefined } : prev));
      if (error) reset();
    },
    [error, reset],
  );

  // Resolve a picked place into the form's coordinate/timezone/label fields in
  // one shot, clearing any prior coordinate errors.
  const selectPlace = useCallback(
    (place: Place) => {
      setForm((prev) => ({
        ...prev,
        latitude: String(place.lat),
        longitude: String(place.lng),
        ianaTimezone: place.tz,
        placeLabel: formatPlaceLabel(place),
      }));
      setErrors((prev) => ({
        ...prev,
        latitude: undefined,
        longitude: undefined,
        ianaTimezone: undefined,
      }));
      if (error) reset();
    },
    [error, reset],
  );

  const clearPlace = useCallback(() => {
    setForm((prev) => ({
      ...prev,
      latitude: '',
      longitude: '',
      ianaTimezone: '',
      placeLabel: '',
    }));
    if (error) reset();
  }, [error, reset]);

  const changePlaceField = useCallback(
    (key: 'latitude' | 'longitude' | 'ianaTimezone', value: string) => setField(key, value),
    [setField],
  );

  const apiError = useMemo(() => {
    if (!error) return null;
    if (isApiError(error)) return error.describe();
    return { title: 'Could not create the chart', message: error.message, canRetry: true };
  }, [error]);

  const handleSubmit = useCallback(async () => {
    const trimmedName = name.trim();
    const nameProblem = trimmedName.length === 0 ? 'Enter a name for this profile.' : undefined;
    const { value, errors: fieldErrors } = validateBirthForm(form);

    setNameError(nameProblem);
    setErrors(fieldErrors);
    if (nameProblem || value === null) return;

    const record = await submit({ name: trimmedName, birth: value });
    if (record) {
      // Replace so Back returns to the list, not this form.
      router.replace(`/chart/${record.id}`);
    }
  }, [name, form, submit, router]);

  return (
    <Screen scroll keyboardAvoiding stars={false}>
      <Text variant="title">Birth details</Text>
      <Text variant="body" color="secondary" style={styles.intro}>
        Enter the moment and place of birth. Calculation runs on the Astrova engine; the result is
        saved on this device.
      </Text>

      {apiError ? (
        <Card padded style={[styles.errorCard, { borderColor: theme.colors.status.danger }]}>
          <Text variant="subheading" color="danger">
            {apiError.title}
          </Text>
          <Text variant="body" color="secondary" style={styles.errorMsg}>
            {apiError.message}
          </Text>
          {apiError.canRetry ? (
            <Button
              title="Try again"
              variant="secondary"
              size="sm"
              onPress={() => void handleSubmit()}
              style={styles.retry}
            />
          ) : null}
        </Card>
      ) : null}

      <Input
        label="Name"
        required
        placeholder="e.g. Aditi"
        value={name}
        onChangeText={(t) => {
          setName(t);
          if (nameError) setNameError(undefined);
          if (error) reset();
        }}
        error={nameError}
        autoCapitalize="words"
        returnKeyType="next"
      />

      <PlaceField
        placeLabel={form.placeLabel}
        latitude={form.latitude}
        longitude={form.longitude}
        ianaTimezone={form.ianaTimezone}
        errors={{
          latitude: errors.latitude,
          longitude: errors.longitude,
          ianaTimezone: errors.ianaTimezone,
        }}
        onSelectPlace={selectPlace}
        onClear={clearPlace}
        onFieldChange={changePlaceField}
      />

      <Text variant="label" color="tertiary" style={styles.groupLabel}>
        DATE OF BIRTH
      </Text>
      <View style={styles.row}>
        <Input
          label="Year"
          required
          placeholder="1990"
          keyboardType="number-pad"
          value={form.year}
          onChangeText={(t) => setField('year', t)}
          error={errors.year}
          containerStyle={styles.cell}
          maxLength={4}
        />
        <Input
          label="Month"
          required
          placeholder="5"
          keyboardType="number-pad"
          value={form.month}
          onChangeText={(t) => setField('month', t)}
          error={errors.month}
          containerStyle={styles.cell}
          maxLength={2}
        />
        <Input
          label="Day"
          required
          placeholder="12"
          keyboardType="number-pad"
          value={form.day}
          onChangeText={(t) => setField('day', t)}
          error={errors.day}
          containerStyle={styles.cell}
          maxLength={2}
        />
      </View>

      <Text variant="label" color="tertiary" style={styles.groupLabel}>
        TIME OF BIRTH (24-HOUR)
      </Text>
      <View style={styles.row}>
        <Input
          label="Hour"
          required
          placeholder="4"
          keyboardType="number-pad"
          value={form.hour}
          onChangeText={(t) => setField('hour', t)}
          error={errors.hour}
          containerStyle={styles.cell}
          maxLength={2}
        />
        <Input
          label="Minute"
          required
          placeholder="30"
          keyboardType="number-pad"
          value={form.minute}
          onChangeText={(t) => setField('minute', t)}
          error={errors.minute}
          containerStyle={styles.cell}
          maxLength={2}
        />
        <View style={styles.cell} />
      </View>

      <SegmentedControl
        label="Time accuracy"
        options={ACCURACY_OPTIONS}
        value={form.timeAccuracy}
        onChange={(v) => setField('timeAccuracy', v)}
        style={styles.segment}
      />

      <Button
        title="Calculate chart"
        onPress={() => void handleSubmit()}
        loading={submitting}
        fullWidth
        size="lg"
        style={styles.submit}
      />
      <Text variant="caption" color="tertiary" align="center" style={styles.footnote}>
        Astrova calculates with the Swiss Ephemeris and never fabricates results. If a value can’t
        be computed, it will tell you rather than guess.
      </Text>
    </Screen>
  );
}

const styles = StyleSheet.create({
  intro: { marginTop: 8, marginBottom: 20 },
  errorCard: { marginBottom: 20, borderWidth: 1 },
  errorMsg: { marginTop: 6 },
  retry: { marginTop: 14, alignSelf: 'flex-start' },
  groupLabel: { marginTop: 20, marginBottom: 8 },
  row: { flexDirection: 'row', marginHorizontal: -6 },
  cell: { flex: 1, marginHorizontal: 6 },
  segment: { marginTop: 20 },
  submit: { marginTop: 32 },
  footnote: { marginTop: 16, paddingHorizontal: 8 },
});
