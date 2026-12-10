"""Test de bout en bout de l'interface, en mode démo (sans clé API ni agents de A)."""
from pathlib import Path

import pytest

pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py")


def test_parcours_complet(monkeypatch):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()                      # « Générer le scénario »
    assert not at.exception
    for _ in range(7):                              # 7 injects dans le scénario de test
        at.text_area[0].input("On isole les postes touchés et on prévient le RSSI.")
        at.button[0].click().run()
        assert not at.exception
    assert any("Score global" in m.label for m in at.metric)
    assert any("Rapport" in t.label for t in at.tabs)


def test_decision_vide_refusee(monkeypatch):
    monkeypatch.setenv("TABLETOP_DEMO", "1")
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.button[0].click().run()
    at.button[0].click().run()                      # valider sans rien écrire
    assert any("Écrivez une décision" in w.value for w in at.warning)
