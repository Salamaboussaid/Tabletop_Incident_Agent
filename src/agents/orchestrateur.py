"""Orchestrateur : Générateur -> Simulateur -> Évaluateur -> Post-Mortem sur un état JSON unique."""
import argparse
import os
from datetime import datetime
from typing import Callable, Optional

from src.agents.generateur import TYPES, NB_INJECTS, generer_scenario
from src.schemas import Evaluation, EtatSimulation
from src.agents.simulateur import (afficher_consequence, afficher_inject,                            demander_decision_console, jouer_simulation)


def sauvegarder(etat: EtatSimulation, dossier="outputs") -> str:
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"simulation_{datetime.now():%Y%m%d_%H%M%S}.json")
    with open(chemin, "w", encoding="utf-8") as f:
        f.write(etat.model_dump_json(indent=2))
    return chemin


def lancer_simulation(
    type_incident: str,
    difficulte: str,
    demander_decision=demander_decision_console,
    afficher=afficher_inject,
    afficher_resultat=afficher_consequence,
    evaluer: Optional[Callable[[EtatSimulation], Evaluation]] = None,      # agent de B
    rediger_postmortem: Optional[Callable[[EtatSimulation], str]] = None,  # agent de B
    dossier_sortie="outputs",
) -> EtatSimulation:
    scenario = generer_scenario(type_incident, difficulte)
    etat = EtatSimulation(scenario=scenario)
    jouer_simulation(etat, demander_decision, afficher, afficher_resultat)
    if evaluer:
        etat.evaluation = evaluer(etat)
    if rediger_postmortem:
        etat.postmortem_md = rediger_postmortem(etat)
    chemin = sauvegarder(etat, dossier_sortie)
    print(f"\nÉtat complet enregistré dans {chemin}")
    return etat


if __name__ == "__main__":
    # python -m src.orchestrateur --type ransomware --difficulte moyenne
    p = argparse.ArgumentParser()
    p.add_argument("--type", choices=list(TYPES), default="ransomware")
    p.add_argument("--difficulte", choices=list(NB_INJECTS), default="moyenne")
    a = p.parse_args()
    lancer_simulation(a.type, a.difficulte)