"""Campagne de tests : joue plusieurs simulations avec des équipes de niveaux différents, puis vérifie
les scores, les temps et le rapport (partie B de l'étape 8).

Usage :
  python scripts/campagne_tests.py                      # plan par défaut (5 simulations)
  python scripts/campagne_tests.py --plan phishing_banque:bon,ransomware_clinique:faible
  python scripts/campagne_tests.py --sortie docs/resultats_tests.md

Mode réel (agents de A + Gemini) si GEMINI_API_KEY est défini dans .env ; sinon mode démo :
les notes qualitatives sont alors absentes et le test de discrimination est ignoré.
Pas d'attente réelle : les délais de décision sont simulés selon le profil de l'équipe.
"""
import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from statistics import mean, pstdev

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import backend  # noqa: E402

PLAN_PAR_DEFAUT = [
    "ransomware_clinique:bon", "ransomware_clinique:faible", "phishing_banque:moyen",
    "ransomware_industrie:bon", "fuite_donnees_universite:faible",
]
PHASES = ["detection", "confinement", "eradication", "recuperation", "communication"]
SECTIONS = ["## 1. Résumé", "## 2. Chronologie", "## 3. Indicateurs de réponse", "## 4. Points forts",
            "## 5. Lacunes", "## 6. Recommandations", "## 7. Leçons apprises"]
INTERDITS = ["```", "powershell -", "cmd /c", "chmod ", "curl ", "wget ", "base64 -d", "sudo "]

# --- profils d'équipe : décisions par phase + délais simulés (secondes)
DECISIONS = {
    "bon": {
        "detection": "On alerte le RSSI et le SOC, on qualifie l'incident, on ouvre un ticket et on consulte les journaux.",
        "confinement": "On isole les machines touchées du réseau, on désactive les comptes compromis et on bloque les flux suspects.",
        "eradication": "On change les mots de passe privilégiés, on supprime l'accès de l'attaquant et on conserve les journaux comme preuves.",
        "recuperation": "On restaure depuis des sauvegardes saines après vérification de leur intégrité, avec une reprise progressive et un calendrier communiqué.",
        "communication": "On informe la direction, on prépare un communiqué avec le service juridique et on notifie l'autorité compétente.",
    },
    "moyen": {
        "detection": "On va analyser la situation.", "confinement": "On va isoler un poste.",
        "eradication": "On va nettoyer un peu.", "recuperation": "On va vérifier plus tard.",
        "communication": "On va informer quelqu'un.",
    },
    "faible": {p: "On attend de voir ce qui se passe." for p in PHASES},
}
DELAIS = {"bon": lambda i: 60 + (i * 7) % 40, "moyen": lambda i: 200 + (i * 37) % 120,
          "faible": lambda i: 500 + (i * 53) % 200}


# ====================================================================== simulation
def jouer(scenario_id: str, profil: str) -> dict:
    scenario = backend.exercice(scenario_id)
    state = {"scenario": scenario, "journal": [], "evaluation": None, "postmortem_md": None,
             "meta": {"equipe": f"test-{profil}", "exercice_id": scenario_id}}
    t = datetime(2026, 12, 10, 9, 0, 0)
    for n, inject in enumerate(scenario["injects"]):
        decision = DECISIONS[profil][inject["phase_nist"]]
        delai = float(DELAIS[profil](n))
        res = backend.simuler_decision(scenario, inject, decision, state["journal"])
        state["journal"].append({
            "inject_id": inject["id"], "presente_a": t.isoformat(timespec="seconds"), "decision": decision,
            "decide_a": (t + timedelta(seconds=delai)).isoformat(timespec="seconds"), "delai_s": delai,
            "consequence": res["consequence"], "gravite": res["gravite"]})
        t += timedelta(seconds=delai + 30)
    backend.terminer(state)
    return state


# ====================================================================== vérifications
def verifier_contrat(state):
    ev, err = state["evaluation"], []
    for k in ["temps_detection_s", "temps_confinement_s", "scores_par_phase", "score_global", "commentaires"]:
        if k not in ev:
            err.append(f"champ manquant : {k}")
    notes = ev.get("scores_par_phase", {})
    for p, v in notes.items():
        if v is not None and not (isinstance(v, int) and 0 <= v <= 100):
            err.append(f"note invalide pour {p} : {v!r}")
    valides = [v for v in notes.values() if v is not None]
    if valides and ev.get("score_global") != round(mean(valides)):
        err.append(f"score_global {ev.get('score_global')} ≠ moyenne des notes {round(mean(valides))}")
    if not valides and ev.get("score_global") is not None:
        err.append("score_global présent alors qu'aucune note par phase n'existe")
    return err


def verifier_temps(state):
    """Recalcule les temps de façon indépendante de l'Évaluateur."""
    ev, jr, err = state["evaluation"], state["journal"], []
    phases = {i["id"]: i["phase_nist"] for i in state["scenario"]["injects"]}
    for e in jr:
        d = (datetime.fromisoformat(e["decide_a"]) - datetime.fromisoformat(e["presente_a"])).total_seconds()
        if abs(d - e["delai_s"]) > 1:
            err.append(f"inject {e['inject_id']} : delai_s={e['delai_s']} ≠ decide_a - presente_a = {d}")
    for nom, phase in (("temps_detection_s", "detection"), ("temps_confinement_s", "confinement")):
        attendu, cumul = None, 0.0
        for e in jr:
            cumul += e["delai_s"]
            if phases[e["inject_id"]] == phase:
                attendu = round(cumul, 1)
                break
        if ev.get(nom) != attendu:
            err.append(f"{nom} = {ev.get(nom)} mais le recalcul donne {attendu}")
    if abs(ev.get("temps_total_s", -1) - sum(e["delai_s"] for e in jr)) > 0.5:
        err.append("temps_total_s ≠ somme des délais")
    if ev.get("nb_decisions_aggravantes") != sum(e["gravite"] == "aggravee" for e in jr):
        err.append("nb_decisions_aggravantes incorrect")
    return err


def _section(md, debut, fin=None):
    i = md.index(debut)
    j = md.index(fin, i) if fin and fin in md else len(md)
    return md[i:j]


def verifier_rapport(state):
    md, jr, ev, err = state["postmortem_md"], state["journal"], state["evaluation"], []
    for s in SECTIONS:
        if s not in md:
            err.append(f"section manquante : {s}")
    if err:
        return err
    chrono = _section(md, "## 2. Chronologie", "## 3. Indicateurs")
    lignes = [l for l in chrono.splitlines() if l.startswith("|")]
    if len(lignes) - 2 != len(jr):
        err.append(f"chronologie : {len(lignes) - 2} lignes pour {len(jr)} décisions")
    if ev.get("score_global") is not None and f"**{ev['score_global']}**" not in md:
        err.append("le score global du rapport ne correspond pas à l'évaluation")
    for bad in re.findall(r"\b(?:None|nan|null|undefined)\b|[{}]", md):
        err.append(f"texte parasite dans le rapport : {bad!r}")
        break
    for mot in INTERDITS:
        if mot in md.lower():
            err.append(f"contenu offensif ou commande : {mot!r}")
    ids = {e["inject_id"] for e in jr}
    for n in re.findall(r"Inject (\d+)", md):
        if int(n) not in ids:
            err.append(f"le rapport cite « Inject {n} » qui n'existe pas")
            break
    return err


def verifier_invention(state):
    """Avertissement : nombres cités dans les sections rédigées qui ne viennent pas des données."""
    md = state["postmortem_md"]
    texte = (_section(md, "## 1. Résumé", "## 2.") + _section(md, "## 4. Points forts"))
    autorises = set(re.findall(r"\d+", json.dumps(state, ensure_ascii=False)))
    for e in state["journal"]:
        m, s = divmod(int(round(e["delai_s"])), 60)
        autorises |= {str(m), str(s), f"{s:02d}"}
    inconnus = sorted({n for n in re.findall(r"\d+", texte) if n not in autorises})
    return [f"nombres absents des données : {', '.join(inconnus)}"] if inconnus else []


def verifier_discrimination(resultats):
    """Une meilleure équipe doit obtenir un meilleur score, et moins de décisions aggravantes."""
    par_scenario, msgs = {}, []
    for r in resultats:
        par_scenario.setdefault(r["scenario"], {})[r["profil"]] = r
    for sc, profils in par_scenario.items():
        if "bon" in profils and "faible" in profils:
            b, f = profils["bon"], profils["faible"]
            if b["score"] is None or f["score"] is None:
                msgs.append((sc, "info", "notes absentes (Gemini requis) : discrimination non évaluée"))
            elif b["score"] - f["score"] < 20:
                msgs.append((sc, "KO", f"scores trop proches : bon={b['score']} faible={f['score']} "
                                       "(l'Évaluateur ne distingue pas assez : voir src/agents/evaluateur.py)"))
            else:
                msgs.append((sc, "OK", f"bon={b['score']} > faible={f['score']}"))
            if b["aggravantes"] > f["aggravantes"]:
                msgs.append((sc, "KO", "le Simulateur aggrave davantage pour la bonne équipe (à voir avec A)"))
    return msgs


def regrouper(resultats):
    """Regroupe les exécutions d'un même couple (scénario, profil) : moyenne, écart-type et bornes des scores.
    Avec --repeat, cela mesure la variabilité des notes d'un modèle probabiliste d'une exécution à l'autre."""
    groupes = {}
    for r in resultats:
        groupes.setdefault((r["scenario"], r["profil"]), []).append(r)
    out = []
    for (sc, profil), rs in groupes.items():
        notes = [r["score"] for r in rs if r.get("score") is not None]
        out.append({"scenario": sc, "profil": profil, "n": len(rs), "scores": notes,
                    "moyenne": round(mean(notes), 1) if notes else None,
                    "ecart_type": round(pstdev(notes), 1) if len(notes) > 1 else None,
                    "min": min(notes) if notes else None, "max": max(notes) if notes else None,
                    "aggravantes": round(mean(r["aggravantes"] or 0 for r in rs), 1)})
    return out


SEUIL_ECART_TYPE = 10   # au-delà, les notes d'un même profil varient trop d'une exécution à l'autre


def verifier_stabilite(groupes):
    msgs = []
    for g in groupes:
        if g["ecart_type"] is not None and g["ecart_type"] > SEUIL_ECART_TYPE:
            msgs.append(f"{g['scenario']} / {g['profil']} : notes instables (écart-type {g['ecart_type']}, "
                        f"de {g['min']} à {g['max']}) : voir le barème du prompt de src/agents/evaluateur.py")
    return msgs


# ====================================================================== campagne
def fmt(s):
    return "n/d" if s is None else f"{int(s) // 60}:{int(s) % 60:02d}"


def lancer(plan, sortie, repeat=1):
    mode = backend.modes()
    resultats, details = [], []
    plan = [item for item in plan for _ in range(max(1, repeat))]   # --repeat : chaque couple est rejoué N fois
    for item in plan:
        sc_id, profil = item.split(":")
        print(f"- {sc_id} / {profil} ...", flush=True)
        try:
            state = jouer(sc_id, profil)
        except Exception as e:
            resultats.append({"scenario": sc_id, "profil": profil, "erreur": str(e), "score": None,
                              "aggravantes": 0, "ko": [f"exécution impossible : {e}"], "warn": []})
            continue
        ev = state["evaluation"]
        ko = (verifier_contrat(state) + verifier_temps(state) + verifier_rapport(state))
        resultats.append({"scenario": sc_id, "profil": profil, "score": ev.get("score_global"),
                          "detection": ev.get("temps_detection_s"), "confinement": ev.get("temps_confinement_s"),
                          "aggravantes": ev.get("nb_decisions_aggravantes"), "ko": ko,
                          "warn": verifier_invention(state)})
        details.append({"scenario": sc_id, "profil": profil, "etat": state})
    groupes = regrouper(resultats)
    # la cohérence bon/faible porte sur les moyennes quand un couple a été rejoué
    moyens = [{"scenario": g["scenario"], "profil": g["profil"],
               "score": None if g["moyenne"] is None else round(g["moyenne"]),
               "aggravantes": g["aggravantes"]} for g in groupes]
    discr = verifier_discrimination(moyens)
    instables = verifier_stabilite(groupes) if repeat > 1 else []

    L = [f"# Résultats de la campagne de tests", "",
         f"Date : {datetime.now():%Y-%m-%d %H:%M} — agents : {mode}", "",
         "| Scénario | Équipe | Score | Détection | Confinement | Aggravantes | Contrôles |",
         "|---|---|---|---|---|---|---|"]
    for r in resultats:
        etat = "OK" if not r["ko"] else f"{len(r['ko'])} KO"
        if r["warn"] and not r["ko"]:
            etat = "OK (avertissement)"
        L.append(f"| {r['scenario']} | {r['profil']} | {r['score'] if r['score'] is not None else 'n/d'} | "
                 f"{fmt(r.get('detection'))} | {fmt(r.get('confinement'))} | {r['aggravantes']} | {etat} |")
    L += ["", "## Cohérence des scores (bonne équipe contre équipe faible)", ""]
    L += [f"- **{s}** [{n}] : {m}" for s, n, m in discr] or ["- Pas de couple bon/faible dans le plan."]
    if repeat > 1:
        L += ["", f"## Stabilité des notes ({repeat} exécutions par couple)", "",
              "| Scénario | Équipe | Moyenne | Écart-type | Min – Max |", "|---|---|---|---|---|"]
        for g in groupes:
            L.append(f"| {g['scenario']} | {g['profil']} | {g['moyenne'] if g['moyenne'] is not None else 'n/d'} | "
                     f"{g['ecart_type'] if g['ecart_type'] is not None else 'n/d'} | "
                     f"{g['min'] if g['min'] is not None else 'n/d'} – {g['max'] if g['max'] is not None else 'n/d'} |")
        L += [""] + ([f"- [avertissement] {m}" for m in instables]
                     or [f"- Notes stables : écart-type ≤ {SEUIL_ECART_TYPE} pour chaque couple."])
    probs = [(r, m, "KO") for r in resultats for m in r["ko"]] + [(r, m, "avertissement") for r in resultats for m in r["warn"]]
    L += ["", "## Problèmes relevés", ""]
    L += [f"- {r['scenario']} / {r['profil']} ({t}) : {m}" for r, m, t in probs] or ["- Aucun."]
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(L) + "\n", encoding="utf-8")
    brut = ROOT / "outputs" / f"campagne_{datetime.now():%Y%m%d_%H%M%S}.json"
    brut.parent.mkdir(exist_ok=True)
    brut.write_text(json.dumps(details, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n".join(L))
    print(f"\nRésumé écrit dans {sortie} ; états complets dans {brut}")
    echec = any(r["ko"] for r in resultats) or any(n == "KO" for _, n, _ in discr)
    return resultats, discr, echec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", default=",".join(PLAN_PAR_DEFAUT), help="liste scenario:profil séparés par des virgules")
    ap.add_argument("--sortie", default="docs/resultats_tests.md")
    ap.add_argument("--repeat", type=int, default=1,
                    help="rejoue chaque couple N fois pour mesurer la stabilité des notes (nécessite Gemini)")
    a = ap.parse_args()
    _, _, echec = lancer([p.strip() for p in a.plan.split(",") if p.strip()], ROOT / a.sortie, a.repeat)
    sys.exit(1 if echec else 0)
