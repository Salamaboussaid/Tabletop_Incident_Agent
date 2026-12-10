import json
from datetime import datetime, timedelta

import pytest

from app import backend

PHASES = {"detection", "confinement", "eradication", "recuperation", "communication"}


@pytest.fixture(autouse=True)
def mode_demo(monkeypatch):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_modes_demo():
    m = backend.modes()
    assert m["Générateur"] == "démo" and m["Simulateur"] == "démo" and m["LLM (Gemini)"] == "désactivé"


def test_bibliotheque_respecte_le_contrat():
    lib = backend.bibliotheque()
    assert len(lib) >= 5
    for e in lib:
        sc = e["scenario"]
        for k in ["titre", "type_incident", "secteur", "taille_organisation", "difficulte",
                  "contexte", "actifs_touches", "ioc_fictifs", "injects"]:
            assert k in sc, f"{e['id']} : champ manquant {k}"
        ids = [i["id"] for i in sc["injects"]]
        assert ids == sorted(set(ids))
        for i in sc["injects"]:
            assert i["phase_nist"] in PHASES
            assert {"id", "heure_simulee", "description", "parties_prenantes"} <= set(i)


def test_generer_scenario_demo_choisit_le_bon_type():
    sc = backend.generer_scenario("phishing", "banque", "500", "facile")
    assert sc["type_incident"] == "phishing" and sc["difficulte"] == "facile"


def test_simulateur_demo_trois_niveaux():
    inj = {"id": 1, "phase_nist": "confinement"}
    assert backend.simuler_decision({}, inj, "ok", [])["gravite"] == "aggravee"
    assert backend.simuler_decision({}, inj, "On isole les machines du réseau", [])["gravite"] == "stable"
    assert backend.simuler_decision({}, inj, "On isole les machines et on désactive les comptes", [])["gravite"] == "contenue"


def test_enregistrer_decision_mesure_le_delai():
    state = {"scenario": backend.exercice("phishing_banque"), "journal": [], "evaluation": None, "postmortem_md": None}
    presente = (datetime.now() - timedelta(seconds=42)).isoformat(timespec="seconds")
    e = backend.enregistrer_decision(state, state["scenario"]["injects"][0], presente, "Alerter le RSSI et qualifier")
    assert 41 <= e["delai_s"] <= 44 and len(state["journal"]) == 1


def test_terminer_sauvegarder_historique(tmp_path, monkeypatch):
    monkeypatch.setattr(backend, "OUTPUTS_DIR", tmp_path)
    state = {"scenario": backend.exercice("ransomware_clinique"),
             "journal": json.load(open("data/test/journal_test.json", encoding="utf-8")),
             "evaluation": None, "postmortem_md": None, "meta": {"equipe": "Test", "date": "2026-12-10T10:00:00"}}
    backend.terminer(state)
    assert state["evaluation"]["temps_detection_s"] == 90.0 and "## 1. Résumé" in state["postmortem_md"]
    nom = backend.sauvegarder(state)
    h = backend.historique()
    assert h[0]["fichier"] == nom and h[0]["équipe"] == "Test"
    assert backend.charger(nom)["scenario"]["titre"] == state["scenario"]["titre"]


def test_mode_reel_utilise_les_agents_de_a(monkeypatch):
    """Les agents de A sont simulés : on vérifie l'adaptation (Pydantic <-> dictionnaires)."""
    pytest.importorskip("pydantic")
    try:
        import src.generateur as gen
        import src.simulateur as sim
    except Exception:
        pytest.skip("agents de A indisponibles")
    monkeypatch.delenv("TABLETOP_DEMO", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "cle-factice")
    assert backend.modes()["Simulateur"] == "réel" and backend.modes()["Générateur"] == "réel"

    sim_sortie = sim.Consequence(consequence="Conséquence simulée.", gravite="contenue")
    monkeypatch.setattr(sim, "generate_json", lambda *a, **k: sim_sortie)
    monkeypatch.setattr(sim, "search", lambda *a, **k: [])
    sc = backend.exercice("fuite_donnees_universite")      # type non géré par le schéma de A
    res = backend.simuler_decision(sc, sc["injects"][0], "On alerte le responsable sécurité.", [])
    assert res == {"consequence": "Conséquence simulée.", "gravite": "contenue"}

    from src.schemas import Scenario
    monkeypatch.setattr(gen, "generer_scenario", lambda t, d: Scenario(**backend.exercice("phishing_banque")))
    assert backend.generer_scenario("phishing", "banque", "500", "facile")["titre"] == "Phishing chez Atlas Crédit"
    # type non géré par A : repli sur la bibliothèque, sans erreur
    assert backend.generer_scenario("fuite_donnees", "éducation", "x", "moyenne")["type_incident"] == "fuite_donnees"
