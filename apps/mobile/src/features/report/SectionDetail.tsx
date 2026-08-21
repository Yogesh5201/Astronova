/**
 * SectionDetail — display-only renderers for the seven derived engine sections.
 *
 * IMPORTANT: like the rest of the report layer, this computes NO astrology. It
 * only lays out what the section readers surfaced from the engine's own output.
 * When a section reader returns nothing (absent / empty / engine-unavailable) it
 * renders an honest one-line note rather than inventing content. The accordion
 * in ./SectionsExplorer decides *when* to mount a section's detail; this module
 * only knows *how* to draw each one.
 */
import React from 'react';
import { StyleSheet, View } from 'react-native';
import { Text, Badge, SignGlyph, type BadgeTone } from '@/components';
import { useTheme } from '@/theme';
import type { DerivedSection } from '@/contract';
import type { AstrovaReport } from '@/contract';
import {
  getDignities,
  getAspects,
  getAshtakavarga,
  getShadbala,
  getYogas,
  getGochara,
  getVargas,
  titleCaseBody,
  type AspectEdge,
} from './sectionReaders';

// --- small shared primitives ----------------------------------------------- //

function MiniLabel({ children }: { children: string }) {
  return (
    <Text variant="overline" color="tertiary" style={styles.miniLabel}>
      {children}
    </Text>
  );
}

function Note({ children }: { children: string }) {
  return (
    <Text variant="caption" color="tertiary" style={styles.note}>
      {children}
    </Text>
  );
}

function Empty({ text }: { text: string }) {
  return <Note>{text}</Note>;
}

function ordinal(n: number | undefined): string | undefined {
  if (n === undefined) return undefined;
  const mod100 = n % 100;
  if (mod100 >= 11 && mod100 <= 13) return `${n}th`;
  switch (n % 10) {
    case 1:
      return `${n}st`;
    case 2:
      return `${n}nd`;
    case 3:
      return `${n}rd`;
    default:
      return `${n}th`;
  }
}

// --- dignities -------------------------------------------------------------- //

const DIGNITY_LABEL: Record<string, string> = {
  exalted: 'Exalted',
  moolatrikona: 'Moolatrikona',
  own_sign: 'Own sign',
  friendly_sign: 'Friendly sign',
  neutral_sign: 'Neutral sign',
  inimical_sign: 'Difficult sign',
  debilitated: 'Debilitated',
};

function dignityTone(dignity: string | undefined): BadgeTone {
  if (dignity === 'exalted' || dignity === 'moolatrikona' || dignity === 'own_sign') {
    return 'benefic';
  }
  if (dignity === 'debilitated' || dignity === 'inimical_sign') return 'malefic';
  return 'neutral';
}

/** Compact degree label (e.g. 3 -> "3°", 12.5 -> "12.5°"); never shows a trailing ".0". */
function fmtDegree(deg: number): string {
  if (Number.isNaN(deg)) return '';
  const rounded = Math.round(deg * 10) / 10;
  return `${Number.isInteger(rounded) ? rounded.toFixed(0) : rounded.toFixed(1)}°`;
}

function DignitiesDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const data = getDignities(report);
  if (!data || data.rows.length === 0) return <Empty text="No dignities to display." />;
  return (
    <View>
      {data.rows.map((r, i) => (
        <View
          key={r.planet}
          style={[
            styles.dignityRow,
            {
              borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
              borderTopColor: theme.colors.border.default,
            },
          ]}
        >
          <Text variant="bodyStrong" style={styles.dignityName} numberOfLines={1}>
            {r.display}
          </Text>
          <View style={styles.dignitySign}>
            <SignGlyph sign={r.signNumber ?? r.signName ?? ''} size={15} color={theme.colors.text.secondary} />
            <Text variant="caption" color="secondary" numberOfLines={1} style={styles.dignitySignName}>
              {r.signName ?? '—'}
            </Text>
          </View>
          <View style={styles.dignityTrailing}>
            {r.dignity ? (
              <Badge tone={dignityTone(r.dignity)} label={DIGNITY_LABEL[r.dignity] ?? r.dignity} />
            ) : (
              <Text variant="caption" color="tertiary">
                —
              </Text>
            )}
            {r.combust === true ? (
              <Badge
                tone="warning"
                label={r.combustSeparation !== undefined ? `Combust ${fmtDegree(r.combustSeparation)}` : 'Combust'}
                style={styles.combustBadge}
              />
            ) : null}
          </View>
        </View>
      ))}
      {data.rows.some((r) => r.combust === true) ? (
        <Note>
          Combust (asta) grahas sit within the Sun&rsquo;s glare and are classically held to be
          weakened; the degree shown is the separation from the Sun.
        </Note>
      ) : null}
      {data.excludedBodies.length > 0 ? (
        <Note>
          {`Rahu & Ketu excluded — ${data.excludedReason ?? 'nodal dignities are disputed and out of scope'}.`}
        </Note>
      ) : null}
    </View>
  );
}

// --- aspects ---------------------------------------------------------------- //

function AspectsDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const edges = getAspects(report);
  if (edges.length === 0) return <Empty text="No aspects to display." />;
  // Group directed edges by the casting graha for a compact, readable list.
  const bySource = new Map<string, AspectEdge[]>();
  for (const e of edges) {
    const list = bySource.get(e.from) ?? [];
    list.push(e);
    bySource.set(e.from, list);
  }
  const sources = [...bySource.keys()];
  return (
    <View>
      {sources.map((src, i) => {
        const list = bySource.get(src) ?? [];
        return (
          <View
            key={src}
            style={[
              styles.aspectRow,
              {
                borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
                borderTopColor: theme.colors.border.default,
              },
            ]}
          >
            <Text variant="bodyStrong" style={styles.aspectSource} numberOfLines={1}>
              {titleCaseBody(src)}
            </Text>
            <Text variant="caption" color="secondary" style={styles.aspectTargets}>
              {list
                .map((e) => {
                  const target = e.to === 'ascendant' ? 'Lagna' : titleCaseBody(e.to);
                  const nth = ordinal(e.nth);
                  return `${target}${nth ? ` · ${nth}` : ''}${e.special ? ' ✦' : ''}`;
                })
                .join(',  ')}
            </Text>
          </View>
        );
      })}
      <Note>✦ marks a classical special aspect (Mars 4/8, Jupiter 5/9, Saturn 3/10).</Note>
    </View>
  );
}

// --- ashtakavarga ----------------------------------------------------------- //

function AshtakavargaDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const data = getAshtakavarga(report);
  if (!data) return <Empty text="No ashtakavarga to display." />;
  return (
    <View>
      {data.sarvaBindus.length === 12 ? (
        <View>
          <MiniLabel>Sarvashtakavarga · bindus by sign</MiniLabel>
          <View style={styles.savGrid}>
            {data.sarvaBindus.map((b, i) => (
              <View key={i} style={styles.savCell}>
                <SignGlyph sign={i + 1} size={14} color={theme.colors.text.tertiary} />
                <Text variant="bodyStrong" style={styles.savBindu}>
                  {b}
                </Text>
              </View>
            ))}
          </View>
          {data.sarvaTotal !== undefined ? (
            <Note>{`Total across all signs: ${data.sarvaTotal} bindus.`}</Note>
          ) : null}
        </View>
      ) : null}
      {data.bhinna.length > 0 ? (
        <View style={styles.bavBlock}>
          <MiniLabel>Per-planet totals (Bhinnashtakavarga)</MiniLabel>
          <View style={styles.bavRow}>
            {data.bhinna.map((r) => (
              <View key={r.planet} style={styles.bavChip}>
                <Text variant="caption" color="secondary">
                  {r.display}
                </Text>
                <Text variant="bodyStrong" style={styles.bavTotal}>
                  {r.total ?? '—'}
                </Text>
              </View>
            ))}
          </View>
        </View>
      ) : null}
    </View>
  );
}

// --- shadbala --------------------------------------------------------------- //

function ShadbalaDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const data = getShadbala(report);
  if (!data || data.ranking.length === 0) return <Empty text="No shadbala to display." />;
  const maxRupas = Math.max(...data.ranking.map((r) => r.totalRupas ?? 0), 0.0001);
  return (
    <View>
      {data.ranking.map((r, i) => {
        const frac = Math.max(0, Math.min(1, (r.totalRupas ?? 0) / maxRupas));
        return (
          <View
            key={r.planet}
            style={[
              styles.shadRow,
              {
                borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
                borderTopColor: theme.colors.border.default,
              },
            ]}
          >
            <Text variant="caption" color="tertiary" style={styles.shadRank}>
              {i + 1}
            </Text>
            <Text variant="bodyStrong" style={styles.shadName} numberOfLines={1}>
              {r.display}
            </Text>
            <View style={styles.shadBarTrack}>
              <View
                style={[
                  styles.shadBarFill,
                  { width: `${frac * 100}%`, backgroundColor: theme.colors.accent.dim },
                ]}
              />
            </View>
            <Text variant="degreeSm" color="secondary" style={styles.shadValue} numberOfLines={1}>
              {r.totalRupas !== undefined ? `${r.totalRupas.toFixed(2)}` : '—'}
            </Text>
          </View>
        );
      })}
      <Note>
        {`Strength in rupas (strongest first).${
          data.complete ? '' : ' Totals omit Drik bala (not yet implemented) — an honest incomplete, never faked.'
        }`}
      </Note>
      {data.missing.length > 0 ? (
        <Note>{`Not in this chart: ${data.missing.map(titleCaseBody).join(', ')}.`}</Note>
      ) : null}
    </View>
  );
}

// --- yogas & doshas --------------------------------------------------------- //

function ChipList({ items, tone }: { items: string[]; tone: BadgeTone }) {
  return (
    <View style={styles.chipRow}>
      {items.map((label, i) => (
        <Badge key={`${label}-${i}`} tone={tone} label={label} style={styles.chip} />
      ))}
    </View>
  );
}

function YogasDetail({ report }: { report: AstrovaReport }) {
  const data = getYogas(report);
  if (!data) return <Empty text="No yogas to display." />;
  return (
    <View>
      <MiniLabel>Yogas present</MiniLabel>
      {data.yogasPresent.length > 0 ? (
        <ChipList items={data.yogasPresent} tone="benefic" />
      ) : (
        <Note>None detected.</Note>
      )}
      <View style={styles.yogaGap}>
        <MiniLabel>Doshas present</MiniLabel>
        {data.doshasPresent.length > 0 ? (
          <ChipList items={data.doshasPresent} tone="warning" />
        ) : (
          <Note>None detected.</Note>
        )}
      </View>
      {data.deferred.length > 0 ? (
        <Note>
          {`Deliberately not computed (never faked): ${data.deferred.map((d) => d.name).join(', ')}.`}
        </Note>
      ) : null}
      {data.missing.length > 0 ? (
        <Note>{`Some checks need grahas absent here: ${data.missing.map(titleCaseBody).join(', ')}.`}</Note>
      ) : null}
    </View>
  );
}

// --- gochara ---------------------------------------------------------------- //

function GocharaDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const data = getGochara(report);
  if (!data || data.transits.length === 0) return <Empty text="No transits to display." />;
  const refLabel = data.referenceKind === 'ascendant' ? 'Ascendant (Lagna)' : 'Moon (Chandra Lagna)';
  return (
    <View>
      <MiniLabel>{`Counted from your ${refLabel}`}</MiniLabel>
      {data.transits.map((t, i) => {
        const tone: BadgeTone =
          t.favorable === true ? 'benefic' : t.favorable === false ? 'malefic' : 'neutral';
        const verdict = t.favorable === true ? 'Favorable' : t.favorable === false ? 'Challenging' : '—';
        return (
          <View
            key={t.planet}
            style={[
              styles.transitRow,
              {
                borderTopWidth: i === 0 ? 0 : theme.borderWidth.hairline,
                borderTopColor: theme.colors.border.default,
              },
            ]}
          >
            <Text variant="bodyStrong" style={styles.transitName} numberOfLines={1}>
              {t.display}
            </Text>
            <Text variant="caption" color="secondary" style={styles.transitHouse}>
              {t.house !== undefined ? `${ordinal(t.house)} house` : '—'}
            </Text>
            <Badge tone={tone} label={verdict} />
          </View>
        );
      })}
    </View>
  );
}

// --- vargas ----------------------------------------------------------------- //

const PRIORITY_VARGAS = ['D1', 'D9', 'D10'];
const VARGA_TITLE: Record<string, string> = {
  D1: 'D1 · Rāśi (birth chart)',
  D9: 'D9 · Navāṁśa (marriage, dharma)',
  D10: 'D10 · Daśāṁśa (career, action)',
};

function VargasDetail({ report }: { report: AstrovaReport }) {
  const theme = useTheme();
  const charts = getVargas(report, PRIORITY_VARGAS);
  const allPresent = getVargas(report);
  if (charts.length === 0 && allPresent.length === 0) {
    return <Empty text="No divisional charts to display." />;
  }
  const others = allPresent.filter((c) => !PRIORITY_VARGAS.includes(c.key));
  return (
    <View>
      {charts.map((chart, ci) => (
        <View key={chart.key} style={ci === 0 ? undefined : styles.vargaGap}>
          <MiniLabel>{VARGA_TITLE[chart.key] ?? chart.key}</MiniLabel>
          <View style={styles.vargaGrid}>
            {chart.bodies.map((b) => (
              <View key={b.body} style={styles.vargaCell}>
                <Text variant="caption" color="tertiary" numberOfLines={1} style={styles.vargaBody}>
                  {b.display}
                </Text>
                <SignGlyph sign={b.signNumber ?? b.signName ?? ''} size={14} color={theme.colors.text.secondary} />
                <Text variant="caption" color="secondary" numberOfLines={1} style={styles.vargaSign}>
                  {b.signName ?? '—'}
                </Text>
              </View>
            ))}
          </View>
        </View>
      ))}
      {others.length > 0 ? (
        <Note>{`Also computed: ${others.map((c) => c.key).join(', ')} (${others.length} more divisional chart${
          others.length === 1 ? '' : 's'
        }).`}</Note>
      ) : null}
    </View>
  );
}

// --- switch ----------------------------------------------------------------- //

export interface SectionDetailProps {
  report: AstrovaReport;
  section: DerivedSection;
}

/** Render the detail for one derived section (display-only). */
export function SectionDetail({ report, section }: SectionDetailProps) {
  switch (section) {
    case 'dignities':
      return <DignitiesDetail report={report} />;
    case 'aspects':
      return <AspectsDetail report={report} />;
    case 'ashtakavarga':
      return <AshtakavargaDetail report={report} />;
    case 'shadbala':
      return <ShadbalaDetail report={report} />;
    case 'yogas':
      return <YogasDetail report={report} />;
    case 'gochara':
      return <GocharaDetail report={report} />;
    case 'vargas':
      return <VargasDetail report={report} />;
    default:
      return null;
  }
}

// styles referenced above use fixed tokens; theme-dependent colors are inlined.
const styles = StyleSheet.create({
  miniLabel: { marginBottom: 8, marginTop: 2 },
  note: { marginTop: 10, lineHeight: 16 },

  dignityRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 9 },
  dignityName: { flex: 1.1, paddingRight: 8 },
  dignitySign: { flex: 1.2, flexDirection: 'row', alignItems: 'center', paddingRight: 8 },
  dignitySignName: { marginLeft: 6, flex: 1 },
  dignityTrailing: { alignItems: 'flex-end' },
  combustBadge: { marginTop: 4 },

  aspectRow: { flexDirection: 'row', alignItems: 'flex-start', paddingVertical: 9 },
  aspectSource: { width: 78, paddingRight: 8 },
  aspectTargets: { flex: 1, lineHeight: 18 },

  savGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  savCell: {
    width: '25%',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 8,
  },
  savBindu: { marginLeft: 6 },
  bavBlock: { marginTop: 16 },
  bavRow: { flexDirection: 'row', flexWrap: 'wrap' },
  bavChip: {
    flexDirection: 'row',
    alignItems: 'center',
    marginRight: 14,
    marginBottom: 6,
  },
  bavTotal: { marginLeft: 6 },

  shadRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 9 },
  shadRank: { width: 18 },
  shadName: { width: 74, paddingRight: 8 },
  shadBarTrack: {
    flex: 1,
    height: 6,
    borderRadius: 999,
    backgroundColor: 'rgba(244, 241, 232, 0.08)',
    overflow: 'hidden',
    marginRight: 10,
  },
  shadBarFill: { height: '100%', borderRadius: 999 },
  shadValue: { width: 48, textAlign: 'right' },

  chipRow: { flexDirection: 'row', flexWrap: 'wrap' },
  chip: { marginRight: 8, marginBottom: 6 },
  yogaGap: { marginTop: 16 },

  transitRow: { flexDirection: 'row', alignItems: 'center', paddingVertical: 9 },
  transitName: { flex: 1, paddingRight: 8 },
  transitHouse: { width: 84, paddingRight: 8 },

  vargaGap: { marginTop: 18 },
  vargaGrid: { flexDirection: 'row', flexWrap: 'wrap' },
  vargaCell: {
    width: '50%',
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 7,
    paddingRight: 8,
  },
  vargaBody: { width: 62, paddingRight: 6 },
  vargaSign: { marginLeft: 6, flex: 1 },
});
