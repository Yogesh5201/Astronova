import sys
import re

with open("apps/mobile/src/features/places/PlaceField.tsx", "r", encoding="utf-8") as f:
    content = f.read()

btn_code = """
      {showNoMatch ? (
        <View style={{ marginBottom: 12 }}>
          <Text variant="caption" color="tertiary" style={styles.noMatch}>
            No match for '{trimmed}' in offline database.
          </Text>
          <Button
            title={isSearchingOnline ? "Searching global map..." : `Search the Web for '${trimmed}'`}
            variant="secondary"
            onPress={searchOnline}
            disabled={isSearchingOnline}
            style={{ marginTop: 8 }}
          />
        </View>
      ) : null}
"""

# Try a regex replace because the quote marks in the original file might be smart quotes
if "Search the Web for" not in content:
    pattern = r"\{showNoMatch \? \(\s*<Text.*?No match for.*?</Text>\s*\) : null\}"
    content = re.sub(pattern, btn_code.strip('\n'), content, flags=re.DOTALL)
    
    with open("apps/mobile/src/features/places/PlaceField.tsx", "w", encoding="utf-8") as f:
        f.write(content)
