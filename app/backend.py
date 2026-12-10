"""Couche d'accès de l'interface aux agents et aux données.

L'interface (streamlit_app.py) n'appelle JAMAIS les agents directement : tout passe par ce fichier.
Si le code de A change (noms de fonctions, signatures), on corrige uniquement ici.

Mode réel : utilise les agents de A (src/generateur.py, src/simulateur.py) s'ils existent et si
            GEMINI_API_KEY est défini.
Mode démo : bibliothèque d'exercices prêts à jouer (data/scenarios/ + data/test/) et simulateur
            à règles simples, quand un agent n'est pas disponible ou si TABLETOP_DEMO=1.
L'Évaluateur et le Post-Mortem (agents de B) sont toujours utilisés ; ils appellent Gemini
seulement si GEMINI_API_KEY est défini, sinon ils fonctionnent sans LLM.
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEST_DIR = ROOT / "data" / "test"
SCENARIOS_DIR = ROOT / "data" / "scenarios"
OUTPUTS_DIR = ROOT / "outputs"

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


# ---------------------------------------------------------------- modes
def _demo_force() -> bool:
    return os.getenv("TABLETOP_DEMO") == "1"


def llm_disponible() -> bool:
    return bool(os.getenv("GEMINI_API_KEY")) and not _demo_force()


def _agent_reel(module: str, nom: str):
    """Retourne la fonction d'un agent de A, ou None s'il est absent, ou s'il n'y a pas de clé Gemini
    (dans ce cas, le mode démo prend le relais)."""
    if not llm_disponible():
        return None
    try:
        return getattr(__import__(module, fromlist=[nom]), nom)
    except Exception:  # module absent, dépendance manquante...
        return None


def modes() -> dict:
    return {
        "Générateur": "réel" if _agent_reel("src.generateur", "generer_scenario") else "démo",
        "Simulateur": "réel" if _agent_reel("src.simulateur", "jouer_inject") else "démo",
        "LLM (Gemini)": "actif" if llm_disponible() else "désactivé",
    }


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- bibliothèque d'exercices
def bibliotheque() -> list:
    """Exercices prêts à jouer : [{"id", "scenario"}], triés par difficulté puis titre."""
    fichiers = sorted(SCENARIOS_DIR.glob("*.json"))
    test = TEST_DIR / "scenario_test.json"
    if test.exists():
        fichiers.append(test)
    out = []
    for f in fichiers:
        sc = json.loads(f.read_text(encoding="utf-8"))
        out.append({"id": "ransomware_clinique" if f == test else f.stem, "scenario": sc})
    ordre = {"facile": 0, "moyenne": 1, "difficile": 2}
    return sorted(out, key=lambda x: (ordre.get(x["scenario"]["difficulte"], 9), x["scenario"]["titre"]))


def exercice(exercice_id: str) -> dict:
    for e in bibliotheque():
        if e["id"] == exercice_id:
            return json.loads(json.dumps(e["scenario"]))  # copie
    raise KeyError(exercice_id)


def generer_scenario(type_incident: str, secteur: str, taille: str, difficulte: str) -> dict:
    """Réel : src.generateur.generer_scenario(type_incident, difficulte) de A (renvoie un objet Pydantic ;
    le secteur et la taille sont imposés par le cadrage, et seuls ransomware et phishing sont gérés).
    Sinon : choisit l'exercice de la bibliothèque le plus proche du type et de la difficulté demandés."""
    reel = _agent_reel("src.generateur", "generer_scenario")
    if reel and type_incident in ("ransomware", "phishing"):
        return reel(type_incident, difficulte).model_dump()
    lib = bibliotheque()
    meilleur = max(lib, key=lambda e: (e["scenario"]["type_incident"] == type_incident,
                                       e["scenario"]["difficulte"] == difficulte))
    return exercice(meilleur["id"])


# ---------------------------------------------------------------- simulation
MOTS_CLES = {
    "detection": ["alert", "préven", "rssi", "soc", "qualif", "analys", "ticket", "journa", "cellule de crise", "vérifi"],
    "confinement": ["isol", "coup", "désactiv", "bloqu", "segment", "déconnect", "mode dégradé", "suspend"],
    "eradication": ["mot de passe", "désactiv", "supprim", "nettoy", "journa", "preuve", "analys", "correctif", "révoqu"],
    "recuperation": ["sauvegarde", "restaur", "vérifi", "progressi", "test", "surveill", "calendrier", "plan"],
    "communication": ["communiqu", "inform", "notifi", "direction", "autorité", "juridique", "client", "patient",
                      "presse", "porte-parole", "assureur", "étudiant"],
}
CONTENUE = {
    "detection": "L'incident est qualifié rapidement et les bonnes personnes sont alertées.",
    "confinement": "La propagation est stoppée et les systèmes critiques restent protégés.",
    "eradication": "La cause est traitée et les preuves sont conservées pour l'enquête.",
    "recuperation": "La reprise est maîtrisée et les données restaurées sont validées.",
    "communication": "Les parties prenantes sont informées à temps et la confiance est préservée.",
}
AGGRAVEE = {
    "detection": "l'alerte tarde et l'attaquant gagne du temps.",
    "confinement": "la propagation continue.",
    "eradication": "l'accès de l'attaquant n'est pas supprimé.",
    "recuperation": "la reprise est risquée sans vérification.",
    "communication": "le silence ou le flou alimente rumeurs et pression.",
}


def _simuler_demo(inject: dict, decision: str) -> dict:
    texte = decision.lower()
    phase = inject["phase_nist"]
    touches = sum(1 for m in MOTS_CLES.get(phase, []) if m in texte)
    if len(texte.split()) < 3 or touches == 0:
        return {"consequence": f"[Démo] La décision ne répond pas clairement à la situation : {AGGRAVEE[phase]}",
                "gravite": "aggravee"}
    if touches == 1:
        return {"consequence": "[Démo] La décision va dans le bon sens mais reste incomplète : précisez qui agit, "
                               "quand et comment.", "gravite": "stable"}
    return {"consequence": "[Démo] " + CONTENUE[phase], "gravite": "contenue"}


def _simuler_reel(jouer_inject, scenario: dict, inject: dict, decision: str, journal: list) -> dict:
    """Appelle src.simulateur.jouer_inject de A. La décision est déjà saisie dans l'interface : on la lui passe
    via une fonction. Le délai mesuré par A est ignoré (il vaudrait ~0) : enregistrer_decision garde celui
    de l'interface. model_construct évite de rejeter un scénario de la bibliothèque (ex. fuite_donnees)."""
    from src.schemas import EtatSimulation, Inject, JournalEntry, Scenario
    etat = EtatSimulation.model_construct(
        scenario=Scenario.model_construct(**scenario),
        journal=[JournalEntry(**e) for e in journal], evaluation=None, postmortem_md=None)
    entree = jouer_inject(etat, Inject(**inject), lambda _inject: decision)
    return {"consequence": entree.consequence, "gravite": entree.gravite}


def simuler_decision(scenario: dict, inject: dict, decision: str, journal: list) -> dict:
    """Retourne {"consequence", "gravite"} : agent de A si disponible, sinon simulateur démo."""
    reel = _agent_reel("src.simulateur", "jouer_inject")
    if reel:
        return _simuler_reel(reel, scenario, inject, decision, journal)
    return _simuler_demo(inject, decision)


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


# ---------------------------------------------------------------- historique
def sauvegarder(state: dict) -> str:
    OUTPUTS_DIR.mkdir(exist_ok=True)
    meta = state.setdefault("meta", {})
    meta.setdefault("date", now_iso())
    nom = "simulation_" + re.sub(r"[^0-9]", "", meta["date"])[:14] + ".json"
    (OUTPUTS_DIR / nom).write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    return nom


def charger(nom: str) -> dict:
    return json.loads((OUTPUTS_DIR / nom).read_text(encoding="utf-8"))


def historique() -> list:
    """Simulations sauvegardées, de la plus récente à la plus ancienne."""
    out = []
    for f in sorted(OUTPUTS_DIR.glob("simulation_*.json"), reverse=True):
        try:
            st = json.loads(f.read_text(encoding="utf-8"))
            ev, sc, meta = st.get("evaluation") or {}, st["scenario"], st.get("meta", {})
            out.append({"fichier": f.name, "date": meta.get("date", ""), "équipe": meta.get("equipe", ""),
                        "exercice": sc["titre"], "type": sc["type_incident"], "difficulté": sc["difficulte"],
                        "score": ev.get("score_global"), "détection (s)": ev.get("temps_detection_s")})
        except (OSError, ValueError, KeyError):
            continue
    return out
