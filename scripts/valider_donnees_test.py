"""Vérifie que les données de test respectent docs/contrat_json.md.
Usage : python scripts/valider_donnees_test.py
"""
import json
from datetime import datetime

PHASES = {"detection", "confinement", "eradication", "recuperation", "communication"}
GRAVITES = {"contenue", "stable", "aggravee"}
erreurs = []

sc = json.load(open("data/test/scenario_test.json", encoding="utf-8"))
jr = json.load(open("data/test/journal_test.json", encoding="utf-8"))

for k in ["titre", "type_incident", "secteur", "taille_organisation", "difficulte",
          "contexte", "actifs_touches", "ioc_fictifs", "injects"]:
    if k not in sc:
        erreurs.append(f"scenario : champ manquant '{k}'")

ids = [i["id"] for i in sc["injects"]]
for i in sc["injects"]:
    for k in ["id", "heure_simulee", "description", "phase_nist", "parties_prenantes"]:
        if k not in i:
            erreurs.append(f"inject {i.get('id')} : champ manquant '{k}'")
    if i["phase_nist"] not in PHASES:
        erreurs.append(f"inject {i['id']} : phase inconnue '{i['phase_nist']}'")

for e in jr:
    for k in ["inject_id", "presente_a", "decision", "decide_a", "delai_s", "consequence", "gravite"]:
        if k not in e:
            erreurs.append(f"journal {e.get('inject_id')} : champ manquant '{k}'")
    if e["inject_id"] not in ids:
        erreurs.append(f"journal : inject_id {e['inject_id']} absent du scénario")
    if e["gravite"] not in GRAVITES:
        erreurs.append(f"journal {e['inject_id']} : gravité inconnue '{e['gravite']}'")
    d = (datetime.fromisoformat(e["decide_a"]) - datetime.fromisoformat(e["presente_a"])).total_seconds()
    if abs(d - e["delai_s"]) > 1:
        erreurs.append(f"journal {e['inject_id']} : delai_s={e['delai_s']} mais decide_a - presente_a = {d}")

print("OK : données conformes au contrat" if not erreurs else "\n".join(erreurs))
