"""Agent Rédacteur-Post-Mortem.

Le rapport mélange deux sources :
- des parties construites en Python à partir des données (chronologie, indicateurs) : exactes, sans invention ;
- des parties rédigées par le LLM (résumé, points forts, lacunes, recommandations, leçons), validées avant usage.
Sans LLM, ou si l'appel échoue, des sections de secours sont produites à partir de règles simples.
"""
import json

NOMS_PHASES = {
    "detection": "Détection", "confinement": "Confinement", "eradication": "Éradication",
    "recuperation": "Récupération", "communication": "Communication",
}
SEUIL_FAIBLE = 60

SYSTEM = """Tu rédiges des parties d'un rapport post-incident pour un exercice tabletop DÉFENSIF et FICTIF.
Écris en français, ton professionnel et factuel. Appuie-toi UNIQUEMENT sur les données fournies :
n'invente ni fait, ni chiffre, ni source externe : n'écris aucun nombre qui ne figure pas dans les données
(hors numéros d'inject). Cite l'inject concerné (ex. « Inject 3 »).
Aucun détail offensif. Chaque recommandation est une action concrète rattachée à UNE phase de réponse,
écrite sous la forme « Phase : action » (détection, confinement, éradication, récupération, communication).
Réponds en JSON strict :
{"resume": "3 à 5 phrases",
 "points_forts": ["..."], "lacunes": ["..."],
 "recommandations": ["..."], "lecons_apprises": ["..."]}
Chaque liste contient 2 à 5 éléments courts."""


def format_duree(s):
    if s is None:
        return "non atteint"
    s = int(round(s))
    m, sec = divmod(s, 60)
    return f"{m} min {sec:02d} s" if m else f"{sec} s"


def _cell(x):
    return str(x).replace("|", "/").replace("\n", " ").strip()


def construire_chronologie(scenario: dict, journal: list) -> str:
    injects = {i["id"]: i for i in scenario["injects"]}
    lignes = ["| Heure simulée | Phase | Inject | Décision de l'équipe | Délai | Gravité | Conséquence |",
              "|---|---|---|---|---|---|---|"]
    for e in journal:
        i = injects.get(e["inject_id"], {})
        lignes.append("| " + " | ".join(_cell(x) for x in [
            i.get("heure_simulee", "?"), NOMS_PHASES.get(i.get("phase_nist"), "?"),
            f"{e['inject_id']}. {i.get('description', '')}", e["decision"],
            format_duree(e["delai_s"]), e["gravite"], e["consequence"]]) + " |")
    return "\n".join(lignes)


def construire_indicateurs(evaluation: dict) -> str:
    if not evaluation:
        return "_Évaluation non disponible._"
    l = ["| Indicateur | Valeur |", "|---|---|",
         f"| Temps de détection | {format_duree(evaluation.get('temps_detection_s'))} |",
         f"| Temps de confinement | {format_duree(evaluation.get('temps_confinement_s'))} |",
         f"| Temps de décision total | {format_duree(evaluation.get('temps_total_s'))} |",
         f"| Temps moyen par décision | {format_duree(evaluation.get('temps_moyen_decision_s'))} |",
         f"| Décisions aggravantes | {evaluation.get('nb_decisions_aggravantes', 'n/d')} |"]
    sg = evaluation.get("score_global")
    l.append(f"| **Score global** | **{sg if sg is not None else 'n/d'}** / 100 |")
    l += ["", "| Phase | Note |", "|---|---|"]
    for p, nom in NOMS_PHASES.items():
        v = (evaluation.get("scores_par_phase") or {}).get(p)
        l.append(f"| {nom} | {v if v is not None else 'non évaluée'} |")
    return "\n".join(l)


def sections_de_secours(state: dict) -> dict:
    """Sections produites par règles simples (sans LLM)."""
    sc, jr, ev = state["scenario"], state["journal"], state.get("evaluation") or {}
    phases = {i["id"]: NOMS_PHASES.get(i["phase_nist"], "?") for i in sc["injects"]}
    forts = [f"Inject {e['inject_id']} ({phases.get(e['inject_id'])}) : {e['decision']}"
             for e in jr if e["gravite"] == "contenue"]
    lacunes = [f"Inject {e['inject_id']} ({phases.get(e['inject_id'])}) : la décision a aggravé la situation."
               for e in jr if e["gravite"] == "aggravee"]
    faibles = [NOMS_PHASES[p] for p, v in (ev.get("scores_par_phase") or {}).items()
               if v is not None and v < SEUIL_FAIBLE]
    lacunes += [f"Phase {n} : note inférieure à {SEUIL_FAIBLE}/100." for n in faibles]
    reco = [f"Renforcer la procédure de la phase {n} et la retravailler lors d'un prochain exercice." for n in faibles]
    return {
        "resume": (f"Exercice {sc['type_incident']} ({sc['secteur']}, difficulté {sc['difficulte']}) : "
                   f"{len(jr)} décisions prises sur {len(sc['injects'])} injects, "
                   f"score global {ev['score_global'] if ev.get('score_global') is not None else 'n/d'}/100. "
                   "Sections rédigées automatiquement sans modèle de langage."),
        "points_forts": forts or ["Aucune décision n'a clairement contenu l'incident."],
        "lacunes": lacunes or ["Aucune lacune majeure détectée automatiquement."],
        "recommandations": reco or ["Refaire l'exercice avec une difficulté supérieure."],
        "lecons_apprises": ["Refaire l'exercice après correction des lacunes identifiées."],
    }


def _liste(x):
    if not isinstance(x, list):
        return None
    out = [str(i).strip() for i in x if str(i).strip()]
    return out[:5] or None


def nombres_inventes(secs: dict, state: dict) -> list:
    """Nombres cités dans les sections rédigées qui ne figurent pas dans les données de l'exercice.
    Sont admis : tout nombre présent dans l'état, les durées en minutes et secondes, et l'échelle /100."""
    import re
    autorises = set(re.findall(r"\d+", json.dumps(state, ensure_ascii=False, default=str))) | {"0", "100"}
    for e in state.get("journal", []):
        m, s = divmod(int(round(e["delai_s"])), 60)
        autorises |= {str(m), str(s), f"{s:02d}"}
    texte = " ".join([str(secs.get("resume", ""))] + [str(x) for k in ("points_forts", "lacunes", "recommandations", "lecons_apprises")
                                                      for x in (secs.get(k) or [])])
    return sorted({n for n in re.findall(r"\d+", texte) if n not in autorises})


def sections_llm(state: dict, essais: int = 2) -> dict:
    """Sections rédigées par le modèle. Si elles contiennent un nombre absent des données, le modèle est
    rappelé une fois avec la liste de ces nombres ; au-delà, la fonction échoue et le secours prend le relais."""
    from src.llm import call_llm
    payload = {"scenario": {k: state["scenario"][k] for k in
                            ("titre", "type_incident", "secteur", "taille_organisation", "difficulte", "contexte")},
               "injects": state["scenario"]["injects"], "journal": state["journal"],
               "evaluation": state.get("evaluation")}
    inconnus = []
    for _ in range(essais):
        if inconnus:
            payload["corrections"] = ("La version précédente citait des nombres absents des données : "
                                      + ", ".join(inconnus) + ". Supprime-les.")
        res = call_llm(SYSTEM, json.dumps(payload, ensure_ascii=False), json_mode=True)
        out = {"resume": str(res.get("resume", "")).strip()}
        for k in ("points_forts", "lacunes", "recommandations", "lecons_apprises"):
            out[k] = _liste(res.get(k))
        if not out["resume"] or any(out[k] is None for k in out if k != "resume"):
            raise ValueError("réponse du LLM incomplète")
        inconnus = nombres_inventes(out, state)
        if not inconnus:
            return out
    raise ValueError("nombres absents des données : " + ", ".join(inconnus))


def _bullets(items):
    return "\n".join(f"- {i}" for i in items)


def rediger_postmortem(state: dict, utiliser_llm: bool = True) -> str:
    sc = state["scenario"]
    secs, note = None, ""
    if utiliser_llm:
        try:
            secs = sections_llm(state)
        except Exception as e:
            note = f"\n> Rédaction par le modèle indisponible ({e}) : sections de secours utilisées.\n"
    if secs is None:
        secs = sections_de_secours(state)
    return f"""# Rapport post-incident : {sc['titre']}

_Exercice tabletop fictif et défensif. Aucune attaque réelle n'a été exécutée._
{note}
## 1. Résumé
{secs['resume']}

## 2. Chronologie
{construire_chronologie(sc, state['journal'])}

## 3. Indicateurs de réponse
{construire_indicateurs(state.get('evaluation'))}

## 4. Points forts
{_bullets(secs['points_forts'])}

## 5. Lacunes
{_bullets(secs['lacunes'])}

## 6. Recommandations
{_bullets(secs['recommandations'])}

## 7. Leçons apprises
{_bullets(secs['lecons_apprises'])}
"""
