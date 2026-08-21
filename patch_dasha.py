import sys

with open("apps/mobile/src/features/report/DashaTree.tsx", "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace(
"""  rowMain: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'baseline',
    paddingRight: 8,
  },
  levelTag: {
    marginLeft: 8,
  },""",
"""  rowMain: {
    flex: 1,
    flexDirection: 'row',
    alignItems: 'baseline',
    paddingRight: 8,
    flexShrink: 1,
  },
  levelTag: {
    marginLeft: 8,
    flexShrink: 1,
  },"""
)

with open("apps/mobile/src/features/report/DashaTree.tsx", "w", encoding="utf-8") as f:
    f.write(content)
