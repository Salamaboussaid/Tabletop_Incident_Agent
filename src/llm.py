"""Appel Gemini partagé.
- call_llm(...)      : texte ou JSON libre (agents de B)
- generate_json(...) : JSON validé par un modèle Pydantic (agents de A)
"""
import json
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


_get_client = get_client   # alias : le code de B utilise ce nom


def _appel(system, prompt, **config):
    """Un appel brut à Gemini ; renvoie le texte de la réponse."""
    cfg = types.GenerateContentConfig(system_instruction=system, **config)
    resp = get_client().models.generate_content(
        model=os.getenv("GEMINI_MODEL", MODEL), contents=prompt, config=cfg)
    return resp.text or ""


def _avec_retries(fonction, retries=5):
    """Exécute `fonction`; attend si le quota gratuit est atteint, réessaie si la réponse est invalide."""
    derniere = None
    for tentative in range(retries):
        try:
            return fonction()
        except Exception as e:
            derniere = e
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                attente = 20 * (tentative + 1)
                print(f"  Quota atteint, pause de {attente}s...")
                time.sleep(attente)
            else:
                print(f"  Tentative {tentative + 1} échouée : {e}")
    raise RuntimeError(f"Appel Gemini échoué : {derniere}")


def call_llm(system: str, prompt: str, json_mode: bool = False, temperature: float = None):
    """Texte (json_mode=False) ou dict/liste issu d'un JSON libre (json_mode=True).
    `temperature` : par défaut 0,7 en texte libre et 0,2 en JSON ; une valeur basse (0) rend les notes
    de l'Évaluateur plus stables d'une exécution à l'autre."""
    if not json_mode:
        t = 0.7 if temperature is None else temperature
        return _avec_retries(lambda: _appel(system, prompt, temperature=t))
    t_json = 0.2 if temperature is None else temperature

    def essai():
        texte = _appel(system, prompt, response_mime_type="application/json", temperature=t_json)
        return json.loads(texte.replace("```json", "").replace("```", "").strip())

    return _avec_retries(essai)


def generate_json(system, prompt, schema, temperature=0.7, retries=5):
    """Renvoie un objet `schema` (modèle Pydantic) validé."""
    return _avec_retries(
        lambda: schema.model_validate_json(_appel(
            system, prompt,
            response_mime_type="application/json",
            response_schema=schema,
            temperature=temperature,
        )),
        retries,
    )
