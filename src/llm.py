import json, os

MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
_client = None


def _get_client():
    global _client
    if _client is None:
        from dotenv import load_dotenv
        from google import genai
        load_dotenv()
        _client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
    return _client


def call_llm(system: str, prompt: str, json_mode: bool = False):
    from google.genai import types
    cfg = types.GenerateContentConfig(
        system_instruction=system,
        response_mime_type="application/json" if json_mode else "text/plain",
        temperature=0.2 if json_mode else 0.7,
    )
    resp = _get_client().models.generate_content(model=os.getenv("GEMINI_MODEL", MODEL), contents=prompt, config=cfg)
    text = resp.text or ""
    if json_mode:
        text = text.replace("```json", "").replace("```", "").strip()
        return json.loads(text)
    return text
