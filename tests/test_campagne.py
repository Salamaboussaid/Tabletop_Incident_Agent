"""Teste la campagne elle-même (mode démo, sans clé API) : les vérifications doivent passer sur des
simulations correctes et détecter des erreurs volontaires."""
import copy
import importlib.util
from pathlib import Path

import pytest

SPEC = importlib.util.spec_from_file_location("campagne", Path(__file__).resolve().parent.parent / "scripts" / "campagne_tests.py")
campagne = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(campagne)


@pytest.fixture(autouse=True)
def demo(monkeypatch):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)


def test_simulation_correcte_passe_les_controles():
    st = campagne.jouer("phishing_banque", "bon")
    assert campagne.verifier_contrat(st) == []
    assert campagne.verifier_temps(st) == []
    assert campagne.verifier_rapport(st) == []


def test_profils_donnent_des_gravites_differentes():
    bon = campagne.jouer("ransomware_clinique", "bon")["evaluation"]["nb_decisions_aggravantes"]
    faible = campagne.jouer("ransomware_clinique", "faible")["evaluation"]["nb_decisions_aggravantes"]
    assert bon < faible


def test_erreur_de_temps_detectee():
    st = campagne.jouer("phishing_banque", "bon")
    st["evaluation"]["temps_detection_s"] += 50
    assert any("temps_detection_s" in e for e in campagne.verifier_temps(st))


def test_rapport_incomplet_detecte():
    st = campagne.jouer("phishing_banque", "bon")
    st["postmortem_md"] = st["postmortem_md"].replace("## 5. Lacunes", "")
    assert any("Lacunes" in e for e in campagne.verifier_rapport(st))


def test_commande_dans_le_rapport_detectee():
    st = campagne.jouer("phishing_banque", "bon")
    st["postmortem_md"] += "\nUtiliser curl http://exemple pour tester."
    assert any("curl" in e for e in campagne.verifier_rapport(st))


def test_score_global_incoherent_detecte():
    st = campagne.jouer("phishing_banque", "bon")
    st["evaluation"]["scores_par_phase"]["detection"] = 80
    st["evaluation"]["score_global"] = 10
    assert campagne.verifier_contrat(st)


def test_discrimination_trop_faible_detectee():
    res = [{"scenario": "x", "profil": "bon", "score": 62, "aggravantes": 0},
           {"scenario": "x", "profil": "faible", "score": 55, "aggravantes": 3}]
    assert any(n == "KO" for _, n, _ in campagne.verifier_discrimination(res))


def test_campagne_complete_en_demo(tmp_path):
    res, discr, echec = campagne.lancer(["phishing_banque:bon", "phishing_banque:faible"], tmp_path / "r.md")
    assert not echec and (tmp_path / "r.md").exists()
    assert "Cohérence des scores" in (tmp_path / "r.md").read_text(encoding="utf-8")


def test_stabilite_des_notes():
    res = [{"scenario": "s", "profil": "bon", "score": n, "aggravantes": 0} for n in (80, 82, 78)]
    g = campagne.regrouper(res)[0]
    assert g["n"] == 3 and g["moyenne"] == 80 and g["min"] == 78 and g["max"] == 82
    assert campagne.verifier_stabilite([g]) == []
    instable = campagne.regrouper([{"scenario": "s", "profil": "bon", "score": n, "aggravantes": 0} for n in (40, 90)])
    assert "notes instables" in campagne.verifier_stabilite(instable)[0]


def test_repeat_en_demo_ne_plante_pas(tmp_path):
    res, discr, echec = campagne.lancer(["phishing_banque:bon"], tmp_path / "r.md", repeat=2)
    assert len(res) == 2 and not echec
    assert "Stabilité des notes" in (tmp_path / "r.md").read_text(encoding="utf-8")
