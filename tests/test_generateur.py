"""Tests du Générateur-Scénario : contrôles du cadrage, boucle de correction, cadrage réimposé."""
import pytest

import src.generateur as gen
from src.schemas import Inject, Scenario


def scenario(n=6, **kw):
    phases = ["detection", "confinement", "eradication", "recuperation", "communication", "communication",
              "detection", "confinement", "eradication"]
    base = dict(titre="Test", type_incident="ransomware", secteur="x", taille_organisation="x", difficulte="facile",
                contexte="Un hôpital fictif.", actifs_touches=["serveur-a.example"], ioc_fictifs=["192.0.2.10", "mal.example"],
                injects=[Inject(id=i + 1, heure_simulee=f"T+{i:02d}:00" if False else f"T+00:{i * 10:02d}",
                                description=f"Inject {i + 1}", phase_nist=phases[i], parties_prenantes=["RSSI"])
                         for i in range(n)])
    return Scenario(**{**base, **kw})


def test_scenario_valide_sans_erreur():
    assert gen.verifier(scenario(), "facile") == []


def test_nombre_d_injects_hors_difficulte():
    assert any("injects" in e for e in gen.verifier(scenario(4), "facile"))
    assert gen.verifier(scenario(9), "difficile") == []


def test_ip_reelle_detectee():
    s = scenario(ioc_fictifs=["8.8.8.8"])
    assert any("IP non fictive" in e for e in gen.verifier(s, "facile"))


def test_domaine_reel_detecte():
    s = scenario(actifs_touches=["site.com"])
    assert any("domaine non fictif" in e for e in gen.verifier(s, "facile"))


def test_commande_interdite_detectee():
    s = scenario(contexte="Exécuter powershell -enc ...")
    assert any("interdit" in e for e in gen.verifier(s, "facile"))


def test_heures_incoherentes():
    s = scenario()
    s.injects[0].heure_simulee = "T+00:30"          # le premier inject doit être à T+00:00
    assert any("T+00:00" in e for e in gen.verifier(s, "facile"))
    s2 = scenario()
    s2.injects[1].heure_simulee = "9h"
    assert any("format" in e for e in gen.verifier(s2, "facile"))


def test_type_ou_difficulte_inconnus():
    with pytest.raises(ValueError):
        gen.generer_scenario("virus", "facile")
    with pytest.raises(ValueError):
        gen.generer_scenario("ransomware", "impossible")


def test_boucle_de_correction(monkeypatch):
    monkeypatch.setattr(gen, "_extraits_rag", lambda t: "extraits")
    prompts, reponses = [], [scenario(ioc_fictifs=["8.8.8.8"]), scenario()]

    def faux(system, prompt, schema, temperature=0.7, retries=5):
        prompts.append(prompt)
        return reponses[len(prompts) - 1]
    monkeypatch.setattr(gen, "generate_json", faux)
    s = gen.generer_scenario("ransomware", "facile")
    assert len(prompts) == 2 and "IP non fictive" in prompts[1]      # les erreurs sont renvoyées au modèle
    assert s.secteur == gen.SECTEUR and s.taille_organisation == gen.TAILLE   # cadrage réimposé


def test_abandon_apres_trois_essais(monkeypatch):
    monkeypatch.setattr(gen, "_extraits_rag", lambda t: "extraits")
    appels = []
    monkeypatch.setattr(gen, "generate_json", lambda *a, **k: appels.append(1) or scenario(ioc_fictifs=["8.8.8.8"]))
    with pytest.raises(RuntimeError):
        gen.generer_scenario("ransomware", "facile")
    assert len(appels) == 3


def test_fuite_de_donnees_non_geree_par_le_generateur():
    with pytest.raises(ValueError):
        gen.generer_scenario("fuite_donnees", "facile")      # cadrage : ransomware et phishing uniquement


def test_requetes_rag_selon_le_type(monkeypatch):
    requetes = []
    monkeypatch.setattr(gen, "search", lambda q, k=3: requetes.append(q) or [])
    gen._extraits_rag("phishing")
    assert any("phishing" in q for q in requetes)
