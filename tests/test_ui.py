"""Tests de bout en bout de l'interface, en mode démo (sans clé API ni agents de A)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

def valider(at):
    return next(b for b in at.button if b.label == "Valider la décision")


APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


@pytest.fixture(autouse=True)
def demo(monkeypatch, tmp_path):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    from app import backend
    monkeypatch.setattr(backend, "OUTPUTS_DIR", tmp_path)


def test_parcours_complet():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.button(key="jouer_phishing_banque").click().run()
    assert not at.exception
    for i in range(6):                                  # 6 injects dans cet exercice
        at.text_area(key=f"dec_{i}").input("On alerte le RSSI, on isole le compte et on analyse les journaux.")
        valider(at).click().run()
        assert not at.exception
    assert any("Rapport post-mortem" in t.label for t in at.tabs)
    assert any("Score global" in m.value for m in at.markdown)


def test_decision_vide_refusee():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="jouer_phishing_banque").click().run()
    valider(at).click().run()
    assert any("Écrivez une décision" in w.value for w in at.warning)


def test_nouvelle_simulation_revient_au_choix():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button(key="jouer_phishing_banque").click().run()
    at.button(key="reset").click().run()
    assert any("Choisissez un exercice" in s.value for s in at.subheader)
