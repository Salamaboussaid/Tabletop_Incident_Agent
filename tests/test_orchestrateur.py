"""Tests de l'orchestrateur : ordre des agents, état sauvegardé puis rechargé, arrêt hors cadrage."""
import json

import pytest

import src.orchestrateur as orch
from src.schemas import EtatSimulation, Evaluation
from tests.test_simulateur import etat as etat_factice


def brancher(monkeypatch, ordre):
    monkeypatch.setattr(orch, "generer_scenario", lambda t, d: ordre.append("generateur") or etat_factice().scenario)

    def jouer(etat, demander, afficher, afficher_resultat):
        ordre.append("simulateur")
        from src.schemas import JournalEntry
        etat.journal.append(JournalEntry(inject_id=1, presente_a="2026-12-10T09:00:00+00:00", decision="d",
                                         decide_a="2026-12-10T09:01:00+00:00", delai_s=60.0, consequence="c",
                                         gravite="contenue"))
        return etat
    monkeypatch.setattr(orch, "jouer_simulation", jouer)


def test_ordre_des_agents_et_etat_sauvegarde(monkeypatch, tmp_path):
    ordre = []
    brancher(monkeypatch, ordre)
    etat = orch.lancer_simulation(
        "ransomware", "facile", evaluer=lambda e: ordre.append("evaluateur") or Evaluation(score_global=70),
        rediger_postmortem=lambda e: ordre.append("postmortem") or "# Rapport", dossier_sortie=str(tmp_path))
    assert ordre == ["generateur", "simulateur", "evaluateur", "postmortem"]
    fichiers = list(tmp_path.glob("simulation_*.json"))
    assert len(fichiers) == 1
    recharge = EtatSimulation.model_validate(json.loads(fichiers[0].read_text(encoding="utf-8")))
    assert recharge.postmortem_md == "# Rapport" and len(recharge.journal) == 1
    assert recharge.evaluation.score_global == 70        # l'évaluation partielle est acceptée par le contrat


def test_agents_de_b_optionnels(monkeypatch, tmp_path):
    ordre = []
    brancher(monkeypatch, ordre)
    etat = orch.lancer_simulation("phishing", "facile", dossier_sortie=str(tmp_path))
    assert ordre == ["generateur", "simulateur"] and etat.evaluation is None and etat.postmortem_md is None


def test_demande_hors_cadrage_s_arrete_proprement(tmp_path):
    with pytest.raises(ValueError):
        orch.lancer_simulation("virus", "facile", dossier_sortie=str(tmp_path))
    assert list(tmp_path.glob("*.json")) == []


def test_les_types_du_cadrage_sont_proposes():
    assert set(orch.TYPES) == {"ransomware", "phishing"}
