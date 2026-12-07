# Contrat JSON de l'état partagé

```json
{
  "scenario": {
    "titre": "str",
    "type_incident": "ransomware | phishing | fuite_donnees",
    "secteur": "str",
    "taille_organisation": "str",
    "difficulte": "facile | moyenne | difficile",
    "contexte": "str",
    "actifs_touches": ["str"],
    "ioc_fictifs": ["str"],
    "injects": [
      {"id": 1, "heure_simulee": "T+00:00", "description": "str", "phase_nist": "detection", "parties_prenantes": ["str"]}
    ]
  },
  "journal": [
    {"inject_id": 1, "presente_a": "ISO8601", "decision": "str", "decide_a": "ISO8601",
     "delai_s": 0.0, "consequence": "str", "gravite": "contenue | stable | aggravee"}
  ],
  "evaluation": {
    "temps_detection_s": 0.0,
    "temps_confinement_s": 0.0,
    "scores_par_phase": {"detection": 0, "confinement": 0, "eradication": 0, "recuperation": 0, "communication": 0},
    "score_global": 0,
    "commentaires": ["str"]
  },
  "postmortem_md": "str"
}
```
Phases utilisées : `detection`, `confinement`, `eradication`, `recuperation`, `communication`.
Règle : aucun contenu offensif exploitable (pas de code d'attaque, pas de commandes d'exploitation).
