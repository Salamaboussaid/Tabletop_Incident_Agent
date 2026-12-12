"""Agent Évaluateur-Temps de réponse.

Deux parties :
1. Métriques de temps calculées en Python (exactes, reproductibles).
2. Notes qualitatives par phase NIST données par le LLM, puis validées et bornées en Python.
"""
import json

PHASES = ["detection", "confinement", "eradication", "recuperation", "communication"]

SYSTEM = """Tu évalues la qualité des décisions d'une équipe lors d'un exercice tabletop défensif,
selon les phases de réponse à incident du NIST. Pour chaque phase PRÉSENTE dans les injects, note de 0 à 100.
Pour une phase absente des injects, mets null. Critères :
- detection : identifier et qualifier l'incident, alerter les bonnes personnes rapidement.
- confinement : limiter la propagation (isolement) sans détruire les preuves ni couper inutilement les services vitaux.
- eradication : supprimer la cause (comptes compromis, accès), conserver les preuves, vérifier.
- recuperation : restaurer depuis des sauvegardes saines, valider l'intégrité, reprise progressive et communiquée.
- communication : informer à temps et honnêtement les parties prenantes (direction, presse, autorités, patients).
Barème à appliquer strictement (même grille pour toutes les phases) :
- 80 à 100 : décision concrète et complète (qui fait quoi, comment, dans quel ordre), conforme aux bonnes pratiques du NIST, sans effet aggravant.
- 40 à 60 : décision pertinente mais vague ou incomplète (il manque qui agit, quand ou comment).
- 0 à 20 : aucune action, décision hors sujet, « Aucune décision prise. », ou décision qui aggrave l'incident (gravité aggravee).
Si une phase compte plusieurs injects, la note reflète l'ensemble de ses décisions. Ne donne jamais une note élevée à une phase sans action concrète.
La gravité et le délai fournis sont des indices : une réponse très lente en détection ou en confinement baisse la note.
Base-toi uniquement sur les décisions et conséquences fournies. Sois exigeant et justifie chaque note par un inject.
Donne 3 à 5 commentaires courts, en français ; chacun cite l'inject (ex. « Inject 3 ») et la décision précise, sans formule générique.
Réponds en JSON strict :
{"scores_par_phase": {"detection": 0, "confinement": 0, "eradication": 0, "recuperation": 0, "communication": 0},
 "commentaires": ["..."]}"""


def calculer_metriques(scenario: dict, journal: list) -> dict:
    """Métriques de temps, calculées sans LLM.

    - temps_detection_s : temps de décision cumulé jusqu'à la 1re décision sur un inject de phase 'detection'.
    - temps_confinement_s : idem pour la phase 'confinement'.
    - temps_total_s : somme de tous les délais de décision.
    - temps_moyen_decision_s : moyenne des délais.
    - nb_decisions_aggravantes : nombre de décisions dont la gravité est 'aggravee'.
    """
    phases = {i["id"]: i["phase_nist"] for i in scenario["injects"]}

    def cumul_jusqu_a(phase):
        total = 0.0
        for e in journal:
            total += e["delai_s"]
            if phases.get(e["inject_id"]) == phase:
                return round(total, 1)
        return None

    delais = [e["delai_s"] for e in journal]
    return {
        "temps_detection_s": cumul_jusqu_a("detection"),
        "temps_confinement_s": cumul_jusqu_a("confinement"),
        "temps_total_s": round(sum(delais), 1),
        "temps_moyen_decision_s": round(sum(delais) / len(delais), 1) if delais else None,
        "nb_decisions_aggravantes": sum(1 for e in journal if e["gravite"] == "aggravee"),
    }


def _note_valide(x):
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return max(0, min(100, round(x)))


def normaliser_scores(brut: dict, scenario: dict) -> dict:
    """Garde les 5 phases : None si absente du scénario, sinon note 0-100 (0 si le LLM l'oublie)."""
    presentes = {i["phase_nist"] for i in scenario["injects"]}
    scores = {}
    for p in PHASES:
        if p not in presentes:
            scores[p] = None
        else:
            n = _note_valide((brut or {}).get(p))
            scores[p] = 0 if n is None else n
    return scores


def score_global(scores: dict):
    notes = [v for v in scores.values() if v is not None]
    return round(sum(notes) / len(notes)) if notes else None


def evaluer(scenario: dict, journal: list, utiliser_llm: bool = True) -> dict:
    metriques = calculer_metriques(scenario, journal)
    brut, commentaires, llm_ok = {}, [], False
    if utiliser_llm:
        from src.llm import call_llm
        prompt = json.dumps({"injects": scenario["injects"], "journal": [
            {k: e[k] for k in ("inject_id", "decision", "consequence", "gravite", "delai_s")} for e in journal
        ]}, ensure_ascii=False)
        try:
            res = call_llm(SYSTEM, prompt, json_mode=True, temperature=0.0)  # 0 : notes stables d'une exécution à l'autre
            brut = res.get("scores_par_phase", {})
            commentaires = [str(c) for c in res.get("commentaires", [])][:5]
            llm_ok = True
        except Exception as e:  # JSON invalide, quota, réseau...
            commentaires = [f"Évaluation qualitative indisponible : {e}"]
    # Sans LLM (ou en cas d'échec), on n'invente pas de notes : None partout.
    scores = normaliser_scores(brut, scenario) if llm_ok else {p: None for p in PHASES}
    return {**metriques, "scores_par_phase": scores, "score_global": score_global(scores),
            "commentaires": commentaires}
