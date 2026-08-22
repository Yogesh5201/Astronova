import os
from openai import AsyncOpenAI
from typing import List, Dict, Any
from .prompts import build_system_prompt

# By default, use OpenAI, but this can easily be pointed to an Ollama,
# Groq, or Gemini-OpenAI-compatible endpoint via environment variables.
# ASTROVA_AI_API_KEY, ASTROVA_AI_BASE_URL, ASTROVA_AI_MODEL

def _get_client() -> AsyncOpenAI:
    api_key = os.getenv("ASTROVA_AI_API_KEY", "dummy-key-for-local-tests")
    base_url = os.getenv("ASTROVA_AI_BASE_URL", None)
    return AsyncOpenAI(api_key=api_key, base_url=base_url)

async def ask_astrova(structured_chart: dict, user_message: str, history: List[Dict[str, str]] = None) -> str:
    """
    Queries the AI Astrologer.
    `history` is an optional list of previous messages: [{"role": "user", "content": "..."}, ...]
    """
    client = _get_client()
    model = os.getenv("ASTROVA_AI_MODEL", "gpt-4o-mini")
    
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
        # In a real environment, we'd log this properly.
        # Fallback response for gracefully handling AI failures (PRD requirement).
        print(f"AI Engine Error: {e}")
        return "I am currently unable to interpret your chart due to a cosmic interruption (AI service unavailable). Please try again later."

async def interpret_specific(structured_chart: dict, topic: str) -> str:
    """
    Focused interpretation without chat history, useful for "Explain my 7th house".
    """
    user_prompt = f"Please explain what my chart says about: {topic}"
    return await ask_astrova(structured_chart, user_prompt)
