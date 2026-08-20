/**
 * Astrova color system — "celestial dark".
 *
 * The palette evokes a night sky: deep indigo grounds, warm starlight text,
 * and gold as the single hero accent (the light of stars), with a small set
 * of celestial secondaries for meaning (benefic teal, retrograde rose,
 * mystic violet). This is a deliberate identity — not a generic near-black
 * surface with an acid accent.
 *
 * `palette` holds raw, named swatches. `darkColors` maps them to semantic
 * roles that the UI actually consumes. Components should only read semantic
 * roles (via the theme), never raw palette values, so a future light theme
 * can remap roles without touching a single screen.
 */

export const palette = {
  // Night sky — indigo/violet depths
  indigo900: '#070720', // deepest well (sunken inputs)
  indigo800: '#0B0B2B', // app background (the night)
  indigo700: '#14143A', // raised surfaces / cards
  indigo600: '#1C1C4A', // overlays / sheets
  indigo500: '#26265C', // hover / pressed raised

  // Starlight — warm neutrals for text on the night
  starlight: '#F4F1E8', // primary text (warm white)
  moonstone: '#D8D6E8', // near-primary
  lavenderGrey: '#B9B7D0', // secondary text
  dusk: '#7C7A9C', // tertiary text / disabled
  slate: '#4A4870', // faint captions on dark

  // Gold — the hero accent (starlight made bright)
  gold: '#E9C46A',
  goldBright: '#F4D98B',
  goldDim: '#B9974A',
  goldDeep: '#7A6330',

  // Celestial secondaries
  violet: '#8B7DD8', // mystic / info
  violetBright: '#A99BEE',
  rose: '#E7A6C4', // retrograde / soft warning
  teal: '#6FD6C4', // benefic / positive
  coral: '#E8846B', // malefic / danger (soft, never harsh red)

  // Absolutes
  white: '#FFFFFF',
  black: '#000000',
} as const;

/** Semantic color roles for the dark (default) theme. */
export const darkColors = {
  // Backgrounds, from deepest to most raised
  bg: {
    base: palette.indigo800,
    sunken: palette.indigo900,
    raised: palette.indigo700,
    overlay: palette.indigo600,
    pressed: palette.indigo500,
  },

  // Hairlines & separators
  border: {
    subtle: 'rgba(233, 196, 106, 0.10)', // faint gold
    default: 'rgba(244, 241, 232, 0.10)', // faint starlight
    strong: 'rgba(244, 241, 232, 0.20)',
    focus: palette.gold,
  },

  // Text
  text: {
    primary: palette.starlight,
    secondary: palette.lavenderGrey,
    tertiary: palette.dusk,
    disabled: palette.slate,
    inverse: palette.indigo800, // text on gold
    accent: palette.gold,
  },

  // Primary accent (gold)
  accent: {
    base: palette.gold,
    bright: palette.goldBright,
    dim: palette.goldDim,
    deep: palette.goldDeep,
    contrast: palette.indigo800, // foreground on an accent fill
  },

  // Celestial secondaries (semantic use)
  celestial: {
    violet: palette.violet,
    violetBright: palette.violetBright,
    rose: palette.rose,
    teal: palette.teal,
    coral: palette.coral,
  },

  // Status
  status: {
    success: palette.teal,
    warning: palette.gold,
    danger: palette.coral,
    info: palette.violet,
  },

  // Domain-specific accents used by the chart/report renderer
  chart: {
    luminary: palette.goldBright, // Sun / Moon
    retrograde: palette.rose, // retrograde marker
    benefic: palette.teal,
    malefic: palette.coral,
    neutral: palette.lavenderGrey,
    ascendant: palette.gold, // the luminous ascendant glyph
  },

  // Decorative
  star: {
    bright: palette.goldBright,
    mid: palette.lavenderGrey,
    faint: palette.slate,
  },

  // Gradient stops for the sky backdrop (top -> bottom)
  gradient: {
    sky: [palette.indigo900, palette.indigo800, '#100F35'] as const,
    accent: [palette.goldBright, palette.gold] as const,
    card: ['rgba(38,38,92,0.55)', 'rgba(20,20,58,0.35)'] as const,
  },

  // Pure values occasionally needed
  common: {
    white: palette.white,
    black: palette.black,
    transparent: 'transparent',
    scrim: 'rgba(7, 7, 32, 0.72)', // modal backdrop
  },
} as const;

export type ColorScheme = typeof darkColors;
