import sys

with open("apps/mobile/src/features/report/SectionsExplorer.tsx", "r", encoding="utf-8") as f:
    content = f.read()

patch_code = """
  // Filter out absent and unavailable sections to clean up the UI
  const visibleStatuses = statuses.filter(s => s.state === 'included');

  if (visibleStatuses.length === 0) return null;
"""

content = content.replace("const statuses = getSectionStatuses(report);", "const statuses = getSectionStatuses(report);\n" + patch_code)
content = content.replace("statuses.map((s, i)", "visibleStatuses.map((s, i)")
content = content.replace("statuses.map((s)", "visibleStatuses.map((s)")
content = content.replace("divider={i < statuses.length - 1}", "divider={i < visibleStatuses.length - 1}")

with open("apps/mobile/src/features/report/SectionsExplorer.tsx", "w", encoding="utf-8") as f:
    f.write(content)
