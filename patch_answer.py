import sys

with open("apps/mobile/src/features/ask/AnswerView.tsx", "r", encoding="utf-8") as f:
    content = f.read()

patch_imports = """
import React, { useState } from 'react';
import { StyleSheet, View, Pressable } from 'react-native';
"""

patch_state = """
export function AnswerView({ answer }: AnswerViewProps) {
  const theme = useTheme();
  const hasNotes = answer.notes.length > 0;
  const [expanded, setExpanded] = useState(false);
  const hasSections = answer.sections.length > 0;
"""

patch_sections = """
      {/* Grounded supporting detail (Read more) */}
      {hasSections ? (
        <View style={styles.sectionContainer}>
          <Pressable onPress={() => setExpanded(!expanded)} style={styles.expandButton}>
            <Text variant="bodyStrong" color="accent">
              {expanded ? 'Read less' : 'Read more (technical explanation)'}
            </Text>
          </Pressable>
          {expanded && (
            <View style={styles.expandedContent}>
              {answer.sections.map((section, si) => (
                <View key={`s${si}`} style={styles.section}>
                  <Text variant="overline" color="accent" style={styles.sectionHeading}>
                    {section.heading}
                  </Text>
                  {section.points.map((pt, pi) => (
                    <Bullet key={`s${si}p${pi}`}>{pt}</Bullet>
                  ))}
                </View>
              ))}
            </View>
          )}
        </View>
      ) : null}
"""

patch_styles = """
  provenance: { marginTop: 6 },
  sectionContainer: { marginTop: 16 },
  expandButton: { paddingVertical: 8 },
  expandedContent: { marginTop: 8 },
});
"""

content = content.replace("import React from 'react';\nimport { StyleSheet, View } from 'react-native';", patch_imports)
content = content.replace("export function AnswerView({ answer }: AnswerViewProps) {\n  const theme = useTheme();\n  const hasNotes = answer.notes.length > 0;", patch_state)

original_sections = """      {/* Grounded supporting detail */}
      {answer.sections.map((section, si) => (
        <View key={`s${si}`} style={styles.section}>
          <Text variant="overline" color="accent" style={styles.sectionHeading}>
            {section.heading}
          </Text>
          {section.points.map((pt, pi) => (
            <Bullet key={`s${si}p${pi}`}>{pt}</Bullet>
          ))}
        </View>
      ))}"""

content = content.replace(original_sections, patch_sections.strip('\n'))
content = content.replace("  provenance: { marginTop: 6 },\n});", patch_styles.strip('\n'))

with open("apps/mobile/src/features/ask/AnswerView.tsx", "w", encoding="utf-8") as f:
    f.write(content)
