import os
from openai import AsyncOpenAI
from typing import List, Dict, Any
from .prompts import build_system_prompt

def _get_client() -> AsyncOpenAI:
    api_key = os.getenv("ASTROVA_AI_API_KEY", "dummy")
    base_url = os.getenv("ASTROVA_AI_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai/")
    return AsyncOpenAI(api_key=api_key, base_url=base_url)

async def ask_astrova(structured_chart: dict, user_message: str, history: List[Dict[str, str]] = None) -> str:
    """
    Queries the AI Astrologer.
    """
    client = _get_client()
    model = os.getenv("ASTROVA_AI_MODEL", "gemini-1.5-pro")
    
    system_prompt = build_system_prompt(structured_chart)
    
    messages = [{"role": "system", "content": system_prompt}]
    
    if history:
        messages.extend(history)
        
    messages.append({"role": "user", "content": user_message})
    
    try:
        response = await client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
            max_tokens=2500
        )
        return response.choices[0].message.content
    except Exception as e:
        print(f"AI Engine Error: {e}")
        # Return the actual error to the user so we can debug it
        return f"I am currently unable to interpret your chart due to a cosmic interruption (AI service unavailable). DEBUG ERROR: {str(e)}"

async def interpret_specific(structured_chart: dict, topic: str) -> str:
    return await ask_astrova(structured_chart, f"Please explain what my chart says about: {topic}")
