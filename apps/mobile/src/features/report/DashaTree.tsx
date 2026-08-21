/**
 * DashaTree — the full Vimśottarī daśā timeline as an expandable tree
 * (mahā → antar → pratyantar), with the period running *now* highlighted.
 *
 * Display-only: it computes NO astrology. The nesting and dates come straight
 * from the engine via ./dashaTree; the only thing derived here is *which* period
 * is currently running, and that is found honestly by locating the window that
 * contains `now` (never guessed — if today falls outside the computed timeline,
 * nothing is highlighted and the UI says so). Replaces the old flat, maha-only
 * DashaTimeline in ReportView.
 */
import React, { useMemo, useState } from 'react';
import { Pressable, StyleSheet, View } from 'react-native';
import { Card, Text, Badge } from '@/components';
import { useTheme, type Theme } from '@/theme';
import { withAlpha } from '@/utils/color';
import type { AstrovaReport } from '@/contract';
import { getDashaTree, findActivePath, type DashaNode } from './dashaTreeReader';

const LEVEL_LABEL = ['Mahādaśā', 'Antardaśā', 'Pratyantardaśā'];

function levelLabel(depth: number): string | undefined {
  return LEVEL_LABEL[depth];
}

interface BranchProps {
  node: DashaNode;
  depth: number;
  isFirst: boolean;
  expanded: Set<string>;
  activeKeys: Set<string>;
  onToggle: (key: string) => void;
  theme: Theme;
}

function DashaBranch({ node, depth, isFirst, expanded, activeKeys, onToggle, theme }: BranchProps) {
  const hasChildren = node.children.length > 0;
  const isOpen = expanded.has(node.key);
  const isActive = activeKeys.has(node.key);
  const topBorder = depth === 0 && !isFirst;
  const dateRange =
    node.start || node.end ? `${node.start ?? '…'} – ${node.end ?? '…'}` : undefined;

  return (
    <View>
      <Pressable
        disabled={!hasChildren}
        onPress={hasChildren ? () => onToggle(node.key) : undefined}
        accessibilityRole={hasChildren ? 'button' : undefined}
        accessibilityState={hasChildren ? { expanded: isOpen } : undefined}
        accessibilityLabel={`${levelLabel(depth) ?? 'Period'} ${node.display}${
          isActive ? ', running now' : ''
        }`}
        style={({ pressed }) => [
          styles.row,
          { paddingLeft: depth * 18 },
          topBorder
            ? { borderTopWidth: theme.borderWidth.hairline, borderTopColor: theme.colors.border.default }
            : null,
          isActive
            ? { backgroundColor: withAlpha(theme.colors.accent.base, 0.1) }
            : pressed && hasChildren
              ? { backgroundColor: theme.colors.bg.pressed }
              : null,
        ]}
      >
        <View style={styles.disclosure}>
          {hasChildren ? (
            <Text variant="caption" color={isActive ? 'accent' : 'tertiary'}>
              {isOpen ? '▾' : '▸'}
            </Text>
          ) : null}
        </View>
        <View style={styles.rowMain}>
          <Text
            variant={depth === 0 ? 'bodyStrong' : 'body'}
            color={isActive ? theme.colors.accent.bright : depth === 0 ? 'primary' : 'secondary'}
            numberOfLines={1}
          >
            {node.display}
          </Text>
          {depth > 0 ? (
            <Text variant="overline" color="tertiary" style={styles.levelTag}>
              {levelLabel(depth) ?? ''}
            </Text>
          ) : null}
        </View>
        {isActive ? <Badge tone="accent" label="Now" style={styles.nowBadge} /> : null}
        {dateRange ? (
          <Text variant="degreeSm" color="tertiary" numberOfLines={1} style={styles.dates}>
            {dateRange}
          </Text>
        ) : null}
      </Pressable>
      {isOpen && hasChildren
        ? node.children.map((child) => (
            <DashaBranch
              key={child.key}
              node={child}
              depth={depth + 1}
              isFirst={false}
              expanded={expanded}
              activeKeys={activeKeys}
              onToggle={onToggle}
              theme={theme}
            />
          ))
        : null}
    </View>
  );
}

export interface DashaTreeProps {
  report: AstrovaReport;
  /** Injectable clock for deterministic active-period detection (defaults to now). */
  now?: Date;
}

export function DashaTree({ report, now }: DashaTreeProps) {
  const theme = useTheme();
  // Freeze a single "now" at mount so the highlight doesn't drift between renders.
  const [mountNow] = useState(() => new Date());
  const effectiveNow = now ?? mountNow;

  const tree = useMemo(() => getDashaTree(report), [report]);
  const activePath = useMemo(() => findActivePath(tree, effectiveNow), [tree, effectiveNow]);
  const activeKeys = useMemo(() => new Set(activePath), [activePath]);

  // Auto-expand the active branch so the current period chain is visible on open.
  const [expanded, setExpanded] = useState<Set<string>>(() => new Set(activePath));
  const onToggle = (key: string) =>
    setExpanded((prev) => {
      const next = new Set(prev);
      if (next.has(key)) next.delete(key);
      else next.add(key);
      return next;
    });

  if (tree.length === 0) return null;
  const hasActive = activePath.length > 0;

  return (
    <View>
      <Text variant="overline" color="tertiary" style={styles.heading}>
        Vimśottarī daśā
      </Text>
      <Card padded>
        {tree.map((node, i) => (
          <DashaBranch
            key={node.key}
            node={node}
            depth={0}
            isFirst={i === 0}
            expanded={expanded}
            activeKeys={activeKeys}
            onToggle={onToggle}
            theme={theme}
          />
        ))}
      </Card>
      <Text variant="caption" color="tertiary" style={styles.legend}>
        {hasActive
          ? 'Highlighted is the period running now. Tap any period with a ▸ to reveal its sub-periods.'
          : "Today falls outside this chart's computed daśā window, so no period is marked current. Tap a period with a ▸ to reveal its sub-periods."}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  heading: {
    marginBottom: 12,
  },
  row: {
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 10,
    borderRadius: 8,
  },
  disclosure: {
    width: 18,
    alignItems: 'center',
    justifyContent: 'center',
  },
  rowMain: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'baseline',
    paddingRight: 8,
    flexShrink: 1,
  },
  levelTag: {
    marginLeft: 8,
    flexShrink: 1,
  },
  nowBadge: {
    marginRight: 8,
  },
  dates: {
    flexShrink: 0,
  },
  legend: {
    marginTop: 10,
    lineHeight: 16,
  },
});
