/**
 * ReportView — the display-only renderer for a saved Astrova report.
 *
 * IMPORTANT: this component computes NO astrology. It reads a report the engine
 * already produced (via the defensive readers in ./readers) and lays it out.
 * Anything the report doesn't contain is simply not shown — the app never fills
 * gaps with invented values. The engine and its report contract are the source
 * of truth; this is the presentation layer over them.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Card, Text, Badge, SignGlyph } from '@/components';
import { useTheme } from '@/theme';
import type { AstrovaReport, BirthDataInput } from '@/contract';
import {
  getAscendant,
  getPlanets,
  getHouses,
  getDashaSequence,
  getCalculationMeta,
  getHighlights,
  formatSignDegree,
  formatBirthDateTime,
  formatCoordinate,
  isoToDate,
  type PlanetRow,
  type AngleInfo,
} from './readers';
import { SectionsOverview } from './SectionsOverview';
import { VerificationCard } from './VerificationCard';

export interface ReportViewProps {
  report: AstrovaReport;
  profileName?: string;
  label?: string;
  birth?: BirthDataInput;
  createdAt?: string;
}

function SectionHeading({ children }: { children: string }) {
  return (
    <Text variant="overline" color="tertiary" style={styles.sectionHeading}>
      {children}
    </Text>
  );
}

// --- header ---------------------------------------------------------------- //

function ReportHeader({
  profileName,
  label,
  birth,
  createdAt,
}: Pick<ReportViewProps, 'profileName' | 'label' | 'birth' | 'createdAt'>) {
  const metaParts: string[] = [];
  if (label) metaParts.push(label);
  if (createdAt) {
    const d = isoToDate(createdAt);
    if (d) metaParts.push(`Saved ${d}`);
  }

  const placeLine: string[] = [];
  if (birth) {
    if (birth.place_label) placeLine.push(birth.place_label);
    placeLine.push(
      `${formatCoordinate(birth.latitude, 'N', 'S')}, ${formatCoordinate(birth.longitude, 'E', 'W')}`,
    );
  }

  return (
    <View style={styles.header}>
      <Text variant="display">{profileName ?? 'Chart'}</Text>
      {metaParts.length > 0 ? (
        <Text variant="caption" color="tertiary" style={styles.headerMeta}>
          {metaParts.join('  ·  ')}
        </Text>
      ) : null}
      {birth ? (
        <View style={styles.birthBlock}>
          <Text variant="bodyStrong" color="secondary">
            {formatBirthDateTime(birth)}
          </Text>
          <Text variant="caption" color="tertiary" style={styles.birthLine}>
            {placeLine.join('  ·  ')}
          </Text>
          <Text variant="caption" color="tertiary">
            {birth.iana_timezone}
            {birth.time_accuracy && birth.time_accuracy !== 'exact'
              ? `  ·  ${birth.time_accuracy} time`
              : ''}
          </Text>
        </View>
      ) : null}
    </View>
  );
}

// --- ascendant hero -------------------------------------------------------- //

function quickSign(planets: PlanetRow[], wanted: 'sun' | 'moon'): string | undefined {
  const row = planets.find((p) => (p.bodyId ?? p.name).toLowerCase() === wanted);
  return row?.sign.name;
}

function AscendantHero({
  ascendant,
  planets,
}: {
  ascendant: AngleInfo;
  planets: PlanetRow[];
}) {
  const signLabel = ascendant.sign.name ?? ascendant.sign.sanskrit;
  const degree = formatSignDegree(ascendant.sign.degreeInSign);
  const sun = quickSign(planets, 'sun');
  const moon = quickSign(planets, 'moon');

  return (
    <Card glow padded style={styles.hero}>
      <View style={styles.heroTop}>
        <SignGlyph sign={ascendant.sign.number ?? signLabel} size={30} ring />
        <View style={styles.heroText}>
          <Text variant="overline" color="accent">
            Ascendant
          </Text>
          <Text variant="title">{signLabel ?? '—'}</Text>
          <Text variant="caption" color="secondary">
            {[degree, ascendant.nakshatra.name
              ? `${ascendant.nakshatra.name}${ascendant.nakshatra.pada ? ` · pada ${ascendant.nakshatra.pada}` : ''}`
              : undefined]
              .filter(Boolean)
              .join('  ·  ') || 'Rising sign'}
          </Text>
        </View>
      </View>
      {(sun || moon) && (
        <View style={styles.quickRow}>
          {moon ? <Badge tone="accent" label={`Moon · ${moon}`} style={styles.quickBadge} /> : null}
          {sun ? <Badge tone="accent" label={`Sun · ${sun}`} style={styles.quickBadge} /> : null}
        </View>
      )}
    </Card>
  );
}

// --- highlights ------------------------------------------------------------ //

function Highlights({ items }: { items: string[] }) {
  if (items.length === 0) return null;
  return (
    <View>
      <SectionHeading>Highlights</SectionHeading>
      <Card padded>
        {items.map((h, i) => (
          <View key={i} style={styles.highlightRow}>
            <Text variant="body" color="accent" style={styles.bullet}>
              ✦
            </Text>
            <Text variant="body" color="secondary" style={styles.flex}>
              {h}
            </Text>
          </View>
        ))}
      </Card>
    </View>
  );
}

// --- planets table --------------------------------------------------------- //

function PlanetsTable({ planets }: { planets: PlanetRow[] }) {
  const theme = useTheme();
  if (planets.length === 0) return null;
  return (
    <View>
      <SectionHeading>Planets</SectionHeading>
      <Card padded>
        <View style={[styles.pRow, styles.pHead]}>
          <Text variant="overline" color="tertiary" style={styles.colBody}>
            Body
          </Text>
          <Text variant="overline" color="tertiary" style={styles.colSign}>
            Sign
          </Text>
          <Text variant="overline" color="tertiary" style={styles.colDeg}>
            Deg
          </Text>
          <Text variant="overline" color="tertiary" style={styles.colHouse}>
            Ho
          </Text>
        </View>
        {planets.map((p, i) => (
          <View
            key={p.key}
            style={[
              styles.pRow,
              {
                borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
                borderTopColor: theme.colors.border.default,
              },
            ]}
          >
            <View style={styles.colBody}>
              <View style={styles.bodyName}>
                <Text variant="bodyStrong" numberOfLines={1}>
                  {p.name}
                </Text>
                {p.retrograde ? (
                  <Text
                    variant="caption"
                    color={theme.colors.chart.retrograde}
                    style={styles.retro}
                    accessibilityLabel="retrograde"
                  >
                    ℞
                  </Text>
                ) : null}
              </View>
              {p.nakshatra.name ? (
                <Text variant="caption" color="tertiary" numberOfLines={1}>
                  {p.nakshatra.name}
                  {p.nakshatra.pada ? ` · ${p.nakshatra.pada}` : ''}
                </Text>
              ) : null}
            </View>
            <View style={styles.colSign}>
              <SignGlyph sign={p.sign.number ?? p.sign.name} size={16} color={theme.colors.text.secondary} />
              <Text variant="caption" color="secondary" numberOfLines={1} style={styles.signName}>
                {p.sign.name ?? '—'}
              </Text>
            </View>
            <Text variant="degreeSm" style={styles.colDeg} numberOfLines={1}>
              {formatSignDegree(p.sign.degreeInSign) ?? '—'}
            </Text>
            <Text variant="degreeSm" color="secondary" style={styles.colHouse} numberOfLines={1}>
              {p.house ?? '—'}
            </Text>
          </View>
        ))}
      </Card>
    </View>
  );
}

// --- houses ---------------------------------------------------------------- //

function Houses({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const houses = getHouses(report);
  if (houses.length === 0) return null;
  return (
    <View>
      <SectionHeading>Houses</SectionHeading>
      <Card padded>
        <View style={styles.houseGrid}>
          {houses.map((h) => (
            <View key={h.house} style={styles.houseCell}>
              <Text variant="degreeSm" color="tertiary" style={styles.houseNum}>
                {h.house}
              </Text>
              <SignGlyph sign={h.signNumber} size={16} color={theme.colors.text.secondary} />
            </View>
          ))}
        </View>
      </Card>
    </View>
  );
}

// --- dasha ----------------------------------------------------------------- //

function DashaTimeline({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const rows = getDashaSequence(report);
  if (rows.length === 0) return null;
  return (
    <View>
      <SectionHeading>Vimśottarī daśā</SectionHeading>
      <Card padded>
        {rows.map((d, i) => (
          <View
            key={d.key}
            style={[
              styles.dashaRow,
              {
                borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
                borderTopColor: theme.colors.border.default,
              },
            ]}
          >
            <Text variant="bodyStrong" style={styles.flex} numberOfLines={1}>
              {d.lord ?? '—'}
            </Text>
            {d.start || d.end ? (
              <Text variant="degreeSm" color="tertiary">
                {d.start ?? '…'} – {d.end ?? '…'}
              </Text>
            ) : null}
          </View>
        ))}
      </Card>
    </View>
  );
}

// --- calculation meta ------------------------------------------------------ //

function MetaRow({ label, value }: { label: string; value?: string }) {
  if (!value) return null;
  return (
    <View style={styles.metaRow}>
      <Text variant="caption" color="tertiary">
        {label}
      </Text>
      <Text variant="caption" color="secondary" style={styles.metaValue} numberOfLines={1}>
        {value}
      </Text>
    </View>
  );
}

function CalculationCard({ report }: { report: AstrovaReport }) {
  const meta = getCalculationMeta(report);
  const ayan =
    meta.ayanamshaName || meta.ayanamshaValue !== undefined
      ? `${meta.ayanamshaName ?? ''}${
          meta.ayanamshaValue !== undefined ? ` (${meta.ayanamshaValue.toFixed(4)}°)` : ''
        }`.trim()
      : undefined;
  if (!ayan && !meta.ephemeris && !meta.utc && !meta.houseSystem) return null;
  return (
    <View>
      <SectionHeading>Calculation</SectionHeading>
      <Card padded>
        <MetaRow label="Ayanamsha" value={ayan} />
        <MetaRow label="House system" value={meta.houseSystem} />
        <MetaRow label="Ephemeris" value={meta.ephemeris} />
        <MetaRow label="UTC" value={meta.utc} />
        <MetaRow label="Local" value={meta.local} />
      </Card>
    </View>
  );
}

// --- compose --------------------------------------------------------------- //

export function ReportView({ report, profileName, label, birth, createdAt }: ReportViewProps) {
  const ascendant = getAscendant(report);
  const planets = getPlanets(report);
  const highlights = getHighlights(report);

  return (
    <View style={styles.container}>
      <ReportHeader profileName={profileName} label={label} birth={birth} createdAt={createdAt} />
      <AscendantHero ascendant={ascendant} planets={planets} />
      <Spacer />
      <Highlights items={highlights} />
      <Spacer />
      <PlanetsTable planets={planets} />
      <Spacer />
      <Houses report={report} />
      <Spacer />
      <DashaTimeline report={report} />
      <Spacer />
      <SectionsOverview report={report} />
      <Spacer />
      <CalculationCard report={report} />
      <Spacer />
      <VerificationCard report={report} />
    </View>
  );
}

function Spacer() {
  return <View style={styles.spacer} />;
}

const styles = StyleSheet.create({
  container: { paddingBottom: 8 },
  spacer: { height: 20 },
  sectionHeading: { marginBottom: 8 },
  flex: { flex: 1 },

  header: { marginBottom: 20 },
  headerMeta: { marginTop: 6 },
  birthBlock: { marginTop: 14 },
  birthLine: { marginTop: 4, marginBottom: 2 },

  hero: {},
  heroTop: { flexDirection: 'row', alignItems: 'center' },
  heroText: { flex: 1, marginLeft: 16 },
  quickRow: { flexDirection: 'row', flexWrap: 'wrap', marginTop: 16 },
  quickBadge: { marginRight: 8, marginBottom: 4 },

  highlightRow: { flexDirection: 'row', alignItems: 'flex-start', paddingVertical: 6 },
  bullet: { marginRight: 10, marginTop: 1 },

  pHead: { paddingBottom: 8 },
  pRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10 },
  colBody: { flex: 1.5, paddingRight: 8 },
  colSign: { flex: 1.3, flexDirection: 'row', alignItems: 'center', paddingRight: 8 },
  colDeg: { width: 64, textAlign: 'right' },
  colHouse: { width: 34, textAlign: 'right' },
  bodyName: { flexDirection: 'row', alignItems: 'center' },
  retro: { marginLeft: 6 },
  signName: { marginLeft: 6, flex: 1 },

  houseGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  houseCell: {
    width: '25%',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 10,
  },
  houseNum: { width: 22, textAlign: 'right', marginRight: 8 },

  dashaRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 10 },

  metaRow: { flexDirection: 'row', justifyContent: 'space-between', paddingVertical: 5 },
  metaValue: { flex: 1, textAlign: 'right', marginLeft: 16 },
});
