import sys

with open("apps/mobile/app/(tabs)/index.tsx", "r", encoding="utf-8") as f:
    content = f.read()

patch_code = """
      <Button
        title="Check Compatibility"
        onPress={() => router.push('/compatibility')}
        variant="secondary"
        style={styles.newButton}
      />
    </View>
"""

if "Check Compatibility" not in content:
    content = content.replace("style={styles.newButton}\n      />\n    </View>", "style={styles.newButton}\n      />\n" + patch_code)
    with open("apps/mobile/app/(tabs)/index.tsx", "w", encoding="utf-8") as f:
        f.write(content)
