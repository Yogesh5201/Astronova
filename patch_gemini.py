import sys

with open("apps/mobile/app/ask/[id].tsx", "r", encoding="utf-8") as f:
    content = f.read()

patch_imports = """
import { useCharts, useConversations } from '@/stores';
import { useApi } from '@/api';
"""
content = content.replace("import { useCharts, useConversations } from '@/stores';", patch_imports.strip('\n'))

patch_state = """
  const { appendMessage, getConversation } = useConversations();
  const { client } = useApi();
"""
content = content.replace("const { appendMessage, getConversation } = useConversations();", patch_state.strip('\n'))

original_send = """
        // 2. Grounded answer, computed offline over the chart.
        const now = new Date();
        const answer = await interpreter.answer(text, chart, { ...context, now });

        // 3. Persist + show the assistant's turn (full answer kept verbatim).
        const lead = answer.paragraphs[0] ?? 'Here is what your chart shows.';
        const assistantMsg = await appendMessage(id, {
          role: 'assistant',
          text: lead,
          answer,
        });
        setMessages((prev) => [...prev, assistantMsg]);
"""

new_send = """
        // 2. Grounded answer, computed offline over the chart.
        const now = new Date();
        let answer = await interpreter.answer(text, chart, { ...context, now });

        // 3. Ask Gemini for the smart, conversational answer!
        let aiText = answer.paragraphs[0] ?? 'Here is what your chart shows.';
        if (chart) {
          try {
            const history = messages.map((m) => ({ role: m.role, text: m.text }));
            const response = await client.postAsk({
              structured_chart: chart,
              message: text,
              history: history
            });
            if (response && response.trim().length > 0) {
              aiText = response;
              answer = { ...answer, paragraphs: [aiText], source: 'cloud' as const };
            }
          } catch (err) {
            console.warn("AI fallback to local", err);
          }
        }

        // 4. Persist + show the assistant's turn (full answer kept verbatim).
        const assistantMsg = await appendMessage(id, {
          role: 'assistant',
          text: aiText,
          answer,
        });
        setMessages((prev) => [...prev, assistantMsg]);
"""
content = content.replace(original_send, new_send.strip('\n'))

# Add `client` to dependency array of useCallback
content = content.replace("    [id, sending, chart, context, interpreter, appendMessage],", "    [id, sending, chart, context, interpreter, appendMessage, client, messages],")

with open("apps/mobile/app/ask/[id].tsx", "w", encoding="utf-8") as f:
    f.write(content)
