import sys

with open("apps/mobile/app/ask/[id].tsx", "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace(
"""import { useCharts, useConversations } from '@/stores';
import { useApi } from '@/api';""",
"""import { useCharts, useConversations, usePreferences } from '@/stores';
import { AstrovaApiClient } from '@/api/client';"""
)

content = content.replace(
"""  const { getConversation, appendMessage } = useConversations();
  const { client } = useApi();""",
"""  const { getConversation, appendMessage } = useConversations();
  const { effectiveApiBaseUrl } = usePreferences();
  const apiClient = useMemo(() => new AstrovaApiClient({ baseUrl: effectiveApiBaseUrl }), [effectiveApiBaseUrl]);"""
)

content = content.replace("const response = await client.postAsk({", "const response = await apiClient.postAsk({")
content = content.replace("client, messages],", "apiClient, messages],")

with open("apps/mobile/app/ask/[id].tsx", "w", encoding="utf-8") as f:
    f.write(content)
