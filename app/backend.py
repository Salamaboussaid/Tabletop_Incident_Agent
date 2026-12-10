"""Couche d'accès de l'interface aux agents.

L'interface (streamlit_app.py) n'appelle JAMAIS les agents directement : tout passe par ce fichier.
Si le code de A change (noms de fonctions, signatures), on corrige uniquement ici.

Mode réel : utilise les agents de A (Générateur, Simulateur) s'ils existent.
Mode démo : utilise les données de test (data/test/) quand un agent n'est pas disponible
            ou quand TABLETOP_DEMO=1. Permet de développer l'interface sans attendre A.
L'Évaluateur et le Post-Mortem (agents de B) sont toujours utilisés ; ils appellent Gemini
seulement si GEMINI_API_KEY est défini, sinon ils fonctionnent sans LLM.
"""
import json
import os
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DIR = ROOT / "data" / "test"

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def _demo_force() -> bool:
    return os.getenv("TABLETOP_DEMO") == "1"


def llm_disponible() -> bool:
    return bool(os.getenv("GEMINI_API_KEY")) and not _demo_force()


def _import_agent(module: str, nom: str):
    """Retourne la fonction d'un agent de A, ou None si elle n'existe pas (encore)."""
    if _demo_force():
        return None
    try:
        return getattr(__import__(module, fromlist=[nom]), nom)
    except (ImportError, AttributeError):
        return None


def modes() -> dict:
    return {
        "Générateur": "réel" if _import_agent("src.agents.generateur", "generer_scenario") else "démo",
        "Simulateur": "réel" if _import_agent("src.agents.simulateur", "simuler_decision") else "démo",
        "LLM (Gemini)": "actif" if llm_disponible() else "désactivé",
    }


def _lire_test(nom: str):
    return json.loads((TEST_DIR / nom).read_text(encoding="utf-8"))


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def generer_scenario(type_incident: str, secteur: str, taille: str, difficulte: str) -> dict:
    """Attendu de A : generer_scenario(type_incident, secteur, taille, difficulte) -> dict (contrat JSON)."""
    reel = _import_agent("src.agents.generateur", "generer_scenario")
    if reel:
        return reel(type_incident, secteur, taille, difficulte)
    return _lire_test("scenario_test.json")


def simuler_decision(scenario: dict, inject: dict, decision: str, journal: list) -> dict:
    """Attendu de A : simuler_decision(scenario, inject, decision, journal) -> {"consequence", "gravite"}."""
    reel = _import_agent("src.agents.simulateur", "simuler_decision")
    if reel:
        return reel(scenario, inject, decision, journal)
    for e in _lire_test("journal_test.json"):
        if e["inject_id"] == inject["id"]:
            return {"consequence": "[Démo] " + e["consequence"], "gravite": e["gravite"]}
    return {"consequence": "[Démo] Décision enregistrée.", "gravite": "stable"}


def enregistrer_decision(state: dict, inject: dict, presente_a: str, decision: str) -> dict:
    """Mesure le délai de décision, appelle le Simulateur et ajoute l'entrée au journal (contrat JSON)."""
    decide_a = now_iso()  # pris AVANT l'appel au simulateur : on mesure la réflexion de l'équipe, pas le LLM
    delai = (datetime.fromisoformat(decide_a) - datetime.fromisoformat(presente_a)).total_seconds()
    res = simuler_decision(state["scenario"], inject, decision, state["journal"])
    entree = {"inject_id": inject["id"], "presente_a": presente_a, "decision": decision,
              "decide_a": decide_a, "delai_s": delai,
              "consequence": res["consequence"], "gravite": res["gravite"]}
    state["journal"].append(entree)
    return entree


def terminer(state: dict) -> dict:
    """Évaluation puis post-mortem (agents de B)."""
    from src.agents.evaluateur import evaluer
    from src.agents.postmortem import rediger_postmortem
    llm = llm_disponible()
    state["evaluation"] = evaluer(state["scenario"], state["journal"], utiliser_llm=llm)
    state["postmortem_md"] = rediger_postmortem(state, utiliser_llm=llm)
    return state
