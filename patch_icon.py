import sys
import json

with open("apps/mobile/app.json", "r", encoding="utf-8") as f:
    data = json.load(f)

data["expo"]["icon"] = "./assets/icon.jpg"

with open("apps/mobile/app.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
