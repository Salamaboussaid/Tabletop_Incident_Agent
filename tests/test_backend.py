import json
from datetime import datetime, timedelta

import pytest

from app import backend


@pytest.fixture(autouse=True)
def mode_demo(monkeypatch):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_modes_demo():
    m = backend.modes()
    assert m["Générateur"] == "démo" and m["Simulateur"] == "démo" and m["LLM (Gemini)"] == "désactivé"


def test_scenario_demo_respecte_le_contrat():
    sc = backend.generer_scenario("ransomware", "santé", "200", "moyenne")
    assert sc["injects"] and {"id", "heure_simulee", "description", "phase_nist", "parties_prenantes"} <= set(sc["injects"][0])


def test_enregistrer_decision_mesure_le_delai():
    state = {"scenario": backend.generer_scenario("ransomware", "santé", "200", "moyenne"),
             "journal": [], "evaluation": None, "postmortem_md": None}
    presente = (datetime.now() - timedelta(seconds=42)).isoformat(timespec="seconds")
    e = backend.enregistrer_decision(state, state["scenario"]["injects"][0], presente, "On isole les postes.")
    assert 41 <= e["delai_s"] <= 44
    assert e["gravite"] in {"contenue", "stable", "aggravee"}
    assert len(state["journal"]) == 1


def test_terminer_sans_cle_api():
    state = {"scenario": backend.generer_scenario("ransomware", "santé", "200", "moyenne"),
             "journal": json.load(open("data/test/journal_test.json", encoding="utf-8")),
             "evaluation": None, "postmortem_md": None}
    backend.terminer(state)
    assert state["evaluation"]["temps_detection_s"] == 90.0
    assert "## 1. Résumé" in state["postmortem_md"]
