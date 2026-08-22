import os
from openai import AsyncOpenAI
from typing import List, Dict, Any
from .prompts import build_system_prompt

def _get_client() -> AsyncOpenAI:
    api_key = os.getenv("ASTROVA_AI_API_KEY", "dummy-key-for-local-tests")
    base_url = os.getenv("ASTROVA_AI_BASE_URL", None)
    # If the user deleted the base_url as instructed earlier, we can safely let OpenAI default to its own URL,
    # OR if they put their proxy URL back, it will use that.
    if base_url and base_url.strip() == "":
        base_url = None
    return AsyncOpenAI(api_key=api_key, base_url=base_url)

async def ask_astrova(structured_chart: dict, user_message: str, history: List[Dict[str, str]] = None) -> str:
    """
    Queries the AI Astrologer via the OpenAI SDK compatibility layer.
    """
    client = _get_client()
    # If user deleted the model env var, fallback to gpt-4o or gemini-pro if base url is google.
    # We will just rely on the env var they set.
    model = os.getenv("ASTROVA_AI_MODEL", "gpt-4o-mini")
    if model and model.strip() == "":
        model = "gpt-4o-mini"
        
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
        return f"I am currently unable to interpret your chart due to a cosmic interruption (AI service unavailable). DEBUG ERROR: {str(e)}"

async def interpret_specific(structured_chart: dict, topic: str) -> str:
    """
    Focused interpretation without chat history, useful for "Explain my 7th house".
    """
    user_prompt = f"Please explain what my chart says about: {topic}"
    return await ask_astrova(structured_chart, user_prompt)
