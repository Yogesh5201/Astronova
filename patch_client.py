import sys

with open("apps/mobile/src/api/client.ts", "r", encoding="utf-8") as f:
    content = f.read()

patch_code = """
  async postAsk(request: { structured_chart: any; message: string; history?: any[] }, signal?: AbortSignal): Promise<string> {
    const body = await this.request('POST', `${API_V1_PREFIX}/ask`, request, signal) as any;
    return body.response;
  }

  async postInterpret(request: { structured_chart: any; topic: string }, signal?: AbortSignal): Promise<string> {
    const body = await this.request('POST', `${API_V1_PREFIX}/interpret`, request, signal) as any;
    return body.response;
  }
"""

if "postAsk" not in content:
    content = content.replace("async postChart(request: ChartRequest", patch_code + "\n  async postChart(request: ChartRequest")
    with open("apps/mobile/src/api/client.ts", "w", encoding="utf-8") as f:
        f.write(content)
