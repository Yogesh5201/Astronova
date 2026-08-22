import os
import httpx
from typing import List, Dict, Any
from .prompts import build_system_prompt

async def ask_astrova(structured_chart: dict, user_message: str, history: List[Dict[str, str]] = None) -> str:
    api_key = os.getenv("ASTROVA_AI_API_KEY", "").strip()
    if not api_key or api_key == "dummy":
        return "I am currently unable to interpret your chart (Missing Gemini API Key)."

    # Strip any accidental whitespace from the environment variable!
    # Default to "gemini-pro" which is Google's auto-updating alias for the latest stable model.
    model_name = os.getenv("ASTROVA_AI_MODEL", "gemini-pro").replace("models/", "").strip()
    
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={api_key}"
    
    system_prompt = build_system_prompt(structured_chart)
    
    payload = {
        "systemInstruction": {
            "parts": [{"text": system_prompt}]
        },
        "contents": [],
        "generationConfig": {
            "temperature": 0.7,
            "maxOutputTokens": 2500
        }
    }
    
    if history:
        for msg in history:
            role = "model" if msg["role"] == "assistant" else "user"
            payload["contents"].append({
                "role": role,
                "parts": [{"text": msg["text"]}]
            })
            
    payload["contents"].append({
        "role": "user",
        "parts": [{"text": user_message}]
    })
    
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(url, json=payload, timeout=60.0)
            data = resp.json()
            
            if resp.status_code != 200:
                print(f"Gemini API Error: {data}")
                return f"Cosmic interruption. DEBUG ERROR: {data.get('error', {}).get('message', str(data))}"
                
            return data["candidates"][0]["content"]["parts"][0]["text"]
            
    except Exception as e:
        print(f"AI Engine HTTP Error: {e}")
        return f"I am currently unable to interpret your chart due to a cosmic interruption (AI service unavailable). DEBUG ERROR: {str(e)}"

async def interpret_specific(structured_chart: dict, topic: str) -> str:
    return await ask_astrova(structured_chart, f"Please explain what my chart says about: {topic}")
