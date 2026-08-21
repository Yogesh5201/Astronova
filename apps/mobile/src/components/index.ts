/**
 * Component library barrel — the shared, themed UI primitives.
 *   import { Screen, Text, Button, Card, Input } from '@/components';
 */
export { Text, type TextProps, type TextColor } from './Text';
export { Screen, type ScreenProps } from './Screen';
export { Starfield, type StarfieldProps } from './Starfield';
export { Card, type CardProps } from './Card';
export { Button, type ButtonProps, type ButtonVariant, type ButtonSize } from './Button';
export { Input, type InputProps } from './Input';
export {
  SegmentedControl,
  type SegmentedControlProps,
  type SegmentOption,
} from './SegmentedControl';
export { Divider, type DividerProps } from './Divider';
export { Badge, type BadgeProps, type BadgeTone } from './Badge';
export { SignGlyph, type SignGlyphProps } from './SignGlyph';
export { ListRow, type ListRowProps } from './ListRow';
export {
  LoadingState,
  EmptyState,
  ErrorState,
  type LoadingStateProps,
  type EmptyStateProps,
  type ErrorStateProps,
} from './StateView';
export * from './KundliChart';
