"""Valide l'exemple de docs/contrat_json.md avec les modèles Pydantic."""
from src.schemas import EtatSimulation

exemple = {
    "scenario": {
        "titre": "Titre", "type_incident": "ransomware", "secteur": "Santé",
        "taille_organisation": "Environ 200 employés", "difficulte": "facile",
        "contexte": "Contexte", "actifs_touches": ["Serveur de fichiers"],
        "ioc_fictifs": ["192.0.2.10"],
        "injects": [{"id": 1, "heure_simulee": "T+00:00", "description": "Alerte",
                     "phase_nist": "detection", "parties_prenantes": ["SOC"]}],
    },
    "journal": [{"inject_id": 1, "presente_a": "2026-12-08T10:00:00+01:00", "decision": "Isoler le poste",
                 "decide_a": "2026-12-08T10:01:00+01:00", "delai_s": 60.0,
                 "consequence": "La propagation est stoppée.", "gravite": "contenue"}],
    "evaluation": {"temps_detection_s": 60.0, "temps_confinement_s": 120.0,
                   "scores_par_phase": {"detection": 0, "confinement": 0, "eradication": 0,
                                        "recuperation": 0, "communication": 0},
                   "score_global": 0, "commentaires": ["ok"]},
    "postmortem_md": "# Rapport",
}
EtatSimulation.model_validate(exemple)
print("Le schéma respecte le contrat JSON.")