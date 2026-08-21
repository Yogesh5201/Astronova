import sys

with open("apps/mobile/app/ask/[id].tsx", "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace("const { getConversation, appendMessage } = useConversations();", "const { getConversation, appendMessage } = useConversations();\n  const { client } = useApi();")

with open("apps/mobile/app/ask/[id].tsx", "w", encoding="utf-8") as f:
    f.write(content)
