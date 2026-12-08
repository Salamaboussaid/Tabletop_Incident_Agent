"""Appel Gemini avec réponse JSON validée par Pydantic."""
import os
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
_client = None


def get_client():
    global _client
    if _client is None:
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def generate_json(system, prompt, schema, temperature=0.7, retries=5):
    """Appelle Gemini et renvoie un objet `schema` (modèle Pydantic) validé."""
    last_error = None
    for attempt in range(retries):
        try:
            resp = get_client().models.generate_content(
                model=MODEL,
                contents=prompt,
                config=types.GenerateContentConfig(
                    system_instruction=system,
                    response_mime_type="application/json",
                    response_schema=schema,
                    temperature=temperature,
                ),
            )
            return schema.model_validate_json(resp.text)
        except Exception as e:
            last_error = e
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                wait = 20 * (attempt + 1)
                print(f"  Quota atteint, pause de {wait}s...")
                time.sleep(wait)
            else:
                print(f"  Tentative {attempt + 1} échouée : {e}")
    raise RuntimeError(f"Appel Gemini échoué : {last_error}")