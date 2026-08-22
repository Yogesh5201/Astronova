import sys
import json

with open("apps/mobile/app.json", "r", encoding="utf-8") as f:
    data = json.load(f)

data["expo"]["android"]["adaptiveIcon"] = {
    "foregroundImage": "./assets/icon.jpg",
    "backgroundColor": "#0B0B2B"
}

with open("apps/mobile/app.json", "w", encoding="utf-8") as f:
    json.dump(data, f, indent=2)
