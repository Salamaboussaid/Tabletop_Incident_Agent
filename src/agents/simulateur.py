"""Agent Simulateur-Décisions : déroule les injects, enregistre les décisions dans le `journal`."""
from datetime import datetime
from typing import Callable

from pydantic import BaseModel

from src.llm import generate_json
from src.rag import search
from src.schemas import EtatSimulation, Gravite, Inject, JournalEntry


class Consequence(BaseModel):
    consequence: str
    gravite: Gravite


SYSTEM = """Tu animes un exercice tabletop de réponse à incident, à usage DÉFENSIF uniquement.
À partir du scénario, de l'historique et de la dernière décision de l'équipe, décris les conséquences :
- une décision pertinente et rapide stabilise ou contient l'incident (gravite : contenue ou stable) ;
- une décision faible, hors sujet ou absente l'aggrave (gravite : aggravee) ;
- fais réagir une partie prenante (direction, communication, patients, presse) quand c'est utile.
Tout est fictif et narratif : aucun code, aucune commande, aucun détail d'exploitation.
Réponds en français, en 2 à 4 phrases."""

PHASE_RECHERCHE = {
    "detection": "detection and analysis of incidents",
    "confinement": "containment of incidents",
    "eradication": "eradication of incidents",
    "recuperation": "recovery after incidents",
    "communication": "communication with stakeholders during incidents",
}


def afficher_inject(inject: Inject):
    print(f"\n=== Inject {inject.id} | {inject.heure_simulee} | phase : {inject.phase_nist} ===")
    print(inject.description)
    print("Parties prenantes :", ", ".join(inject.parties_prenantes))


def demander_decision_console(inject: Inject) -> str:
    return input("\nVotre décision : ")


def afficher_consequence(entree: JournalEntry):
    print(f"\n-> [{entree.gravite}] {entree.consequence}  (décision en {entree.delai_s}s)")


def _iso(dt: datetime) -> str:
    return dt.astimezone().isoformat(timespec="seconds")


def jouer_inject(etat: EtatSimulation, inject: Inject,
                 demander_decision: Callable[[Inject], str]) -> JournalEntry:
    presente = datetime.now()
    decision = (demander_decision(inject) or "").strip() or "Aucune décision prise."
    decide = datetime.now()

    historique = "\n".join(
        f"- inject {e.inject_id} : décision = {e.decision} -> {e.consequence} ({e.gravite})"
        for e in etat.journal
    ) or "(début de l'exercice)"
    refs = "\n".join(
        f"[{r['source']} p.{r['page']}] {r['text'][:500]}"
        for r in search(PHASE_RECHERCHE[inject.phase_nist], k=2)
    )
    prompt = (
        f"Scénario : {etat.scenario.titre}\nContexte : {etat.scenario.contexte}\n\n"
        f"Historique :\n{historique}\n\n"
        f"Inject courant ({inject.heure_simulee}, phase {inject.phase_nist}) : {inject.description}\n"
        f"Décision de l'équipe : {decision}\n\n"
        f"Bonnes pratiques de référence :\n{refs}\n\n"
        "Décris les conséquences et donne la gravité."
    )
    sortie = generate_json(SYSTEM, prompt, Consequence, temperature=0.6)

    entree = JournalEntry(
        inject_id=inject.id,
        presente_a=_iso(presente),
        decision=decision,
        decide_a=_iso(decide),
        delai_s=round((decide - presente).total_seconds(), 1),
        consequence=sortie.consequence,
        gravite=sortie.gravite,
    )
    etat.journal.append(entree)
    return entree


def jouer_simulation(etat: EtatSimulation,
                     demander_decision: Callable[[Inject], str] = demander_decision_console,
                     afficher=afficher_inject,
                     afficher_resultat=afficher_consequence) -> EtatSimulation:
    for inject in etat.scenario.injects:
        afficher(inject)
        entree = jouer_inject(etat, inject, demander_decision)
        afficher_resultat(entree)
    return etat