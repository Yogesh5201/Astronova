/**
 * Client-side birth-data validation — instant, offline feedback before a
 * request is ever sent. The SERVER remains authoritative (it re-validates every
 * field and owns timezone resolution); this mirror only catches obvious
 * mistakes early so the user isn't waiting on a round-trip to learn they typed
 * a 13th month. It never coerces silently — an invalid field produces an error,
 * not a "fixed" value.
 *
 * Ranges mirror `apps/api` schemas / the engine's BirthData contract.
 */
import type { BirthDataInput, TimeAccuracy } from '@/contract';

/** The raw form shape: every field is a string as typed by the user. */
export interface BirthFormValues {
  year: string;
  month: string;
  day: string;
  hour: string;
  minute: string;
  latitude: string;
  longitude: string;
  ianaTimezone: string;
  placeLabel: string;
  timeAccuracy: TimeAccuracy;
}

export type BirthFieldError = Partial<Record<keyof BirthFormValues, string>>;

export interface BirthValidationResult {
  value: BirthDataInput | null;
  errors: BirthFieldError;
}

const DAYS_IN_MONTH = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];

function isLeapYear(y: number): boolean {
  return (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;
}

function parseIntStrict(raw: string): number | null {
  const s = raw.trim();
  if (!/^-?\d+$/.test(s)) return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

function parseFloatStrict(raw: string): number | null {
  const s = raw.trim();
  if (!/^-?\d+(\.\d+)?$/.test(s)) return null;
  const n = Number(s);
  return Number.isFinite(n) ? n : null;
}

/** Validate a birth form and, if fully valid, return the API-ready value. */
export function validateBirthForm(v: BirthFormValues): BirthValidationResult {
  const errors: BirthFieldError = {};

  const year = parseIntStrict(v.year);
  if (year === null || year < 1 || year > 9999) errors.year = 'Enter a year (1–9999).';

  const month = parseIntStrict(v.month);
  if (month === null || month < 1 || month > 12) errors.month = 'Enter a month (1–12).';

  const day = parseIntStrict(v.day);
  if (day === null || day < 1 || day > 31) {
    errors.day = 'Enter a day (1–31).';
  } else if (month !== null && month >= 1 && month <= 12 && year !== null) {
    const max = month === 2 && isLeapYear(year) ? 29 : DAYS_IN_MONTH[month - 1];
    if (day > max) errors.day = `That month has ${max} days.`;
  }

  const hour = parseIntStrict(v.hour);
  if (hour === null || hour < 0 || hour > 23) errors.hour = 'Enter an hour (0–23).';

  const minute = parseIntStrict(v.minute);
  if (minute === null || minute < 0 || minute > 59) errors.minute = 'Enter minutes (0–59).';

  const latitude = parseFloatStrict(v.latitude);
  if (latitude === null || latitude < -90 || latitude > 90) {
    errors.latitude = 'Latitude must be between −90 and 90.';
  }

  const longitude = parseFloatStrict(v.longitude);
  if (longitude === null || longitude < -180 || longitude > 180) {
    errors.longitude = 'Longitude must be between −180 and 180.';
  }

  const tz = v.ianaTimezone.trim();
  if (tz.length === 0) {
    errors.ianaTimezone = 'Enter an IANA time zone, e.g. Asia/Kolkata.';
  }

  if (Object.keys(errors).length > 0) {
    return { value: null, errors };
  }

  const placeLabel = v.placeLabel.trim();
  const value: BirthDataInput = {
    year: year as number,
    month: month as number,
    day: day as number,
    hour: hour as number,
    minute: minute as number,
    second: 0,
    latitude: latitude as number,
    longitude: longitude as number,
    iana_timezone: tz,
    time_accuracy: v.timeAccuracy,
    place_label: placeLabel.length > 0 ? placeLabel : null,
    fold: 0,
  };
  return { value, errors: {} };
}

/** Whether an errors object has any entries. */
export function hasErrors(errors: BirthFieldError): boolean {
  return Object.keys(errors).length > 0;
}
