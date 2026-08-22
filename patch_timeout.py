import sys

with open("apps/mobile/src/api/config.ts", "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace(
    "export const DEFAULT_TIMEOUT_MS = 20_000;",
    "export const DEFAULT_TIMEOUT_MS = 60_000; // Increased to 60s to allow Render cold starts"
)

with open("apps/mobile/src/api/config.ts", "w", encoding="utf-8") as f:
    f.write(content)
