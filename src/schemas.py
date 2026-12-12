"""Contrat JSON de l'état partagé (docs/contrat_json.md) en modèles Pydantic."""
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

Phase = Literal["detection", "confinement", "eradication", "recuperation", "communication"]
TypeIncident = Literal["ransomware", "phishing"]
Difficulte = Literal["facile", "moyenne", "difficile"]
Gravite = Literal["contenue", "stable", "aggravee"]


class Inject(BaseModel):
    id: int
    heure_simulee: str                 # "T+00:00"
    description: str
    phase_nist: Phase
    parties_prenantes: List[str]


class Scenario(BaseModel):
    titre: str
    type_incident: TypeIncident
    secteur: str
    taille_organisation: str
    difficulte: Difficulte
    contexte: str
    actifs_touches: List[str]
    ioc_fictifs: List[str]
    injects: List[Inject]


class JournalEntry(BaseModel):
    inject_id: int
    presente_a: str                    # ISO8601
    decision: str
    decide_a: str                      # ISO8601
    delai_s: float
    consequence: str
    gravite: Gravite


class Evaluation(BaseModel):
    """Sortie de l'Évaluateur. Les champs peuvent être vides (None) : phase jamais atteinte, ou notes absentes
    quand le modèle de langage n'est pas disponible (l'Évaluateur n'invente jamais de note)."""
    temps_detection_s: Optional[float] = None
    temps_confinement_s: Optional[float] = None
    temps_total_s: Optional[float] = None
    temps_moyen_decision_s: Optional[float] = None
    nb_decisions_aggravantes: Optional[int] = None
    scores_par_phase: Dict[str, Optional[int]] = Field(default_factory=dict)  # detection ... communication
    score_global: Optional[int] = None
    commentaires: List[str] = Field(default_factory=list)


class EtatSimulation(BaseModel):
    scenario: Scenario
    journal: List[JournalEntry] = Field(default_factory=list)
    evaluation: Optional[Evaluation] = None      # rempli par l'Évaluateur (B)
    postmortem_md: Optional[str] = None          # rempli par le Rédacteur (B)