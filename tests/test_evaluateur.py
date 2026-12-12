import json
from src.agents.evaluateur import calculer_metriques, normaliser_scores, score_global, evaluer

SCENARIO = json.load(open("data/test/scenario_test.json", encoding="utf-8"))
JOURNAL = json.load(open("data/test/journal_test.json", encoding="utf-8"))


def test_metriques_temps():
    m = calculer_metriques(SCENARIO, JOURNAL)
    assert m["temps_detection_s"] == 90.0
    assert m["temps_confinement_s"] == 270.0
    assert m["temps_total_s"] == 1380.0
    assert m["nb_decisions_aggravantes"] == 1


def test_phase_jamais_atteinte_donne_none():
    court = JOURNAL[:1]  # seul l'inject 1 (detection) a une décision
    m = calculer_metriques(SCENARIO, court)
    assert m["temps_confinement_s"] is None


def test_scores_bornes_et_valides():
    brut = {"detection": 150, "confinement": "bon", "eradication": -5, "recuperation": 70.4}
    s = normaliser_scores(brut, SCENARIO)
    assert s["detection"] == 100       # borné
    assert s["confinement"] == 0       # invalide -> 0
    assert s["eradication"] == 0       # borné
    assert s["recuperation"] == 70
    assert s["communication"] == 0     # oubliée par le LLM -> 0


def test_phase_absente_du_scenario():
    sc = {"injects": [{"id": 1, "phase_nist": "detection"}]}
    s = normaliser_scores({"detection": 80}, sc)
    assert s["confinement"] is None
    assert score_global(s) == 80


def test_evaluer_sans_llm_format():
    r = evaluer(SCENARIO, JOURNAL, utiliser_llm=False)
    for k in ["temps_detection_s", "temps_confinement_s", "scores_par_phase", "score_global", "commentaires"]:
        assert k in r


def test_sans_llm_pas_de_notes_inventees():
    r = evaluer(SCENARIO, JOURNAL, utiliser_llm=False)
    assert all(v is None for v in r["scores_par_phase"].values())
    assert r["score_global"] is None


def test_evaluer_avec_llm_simule(monkeypatch):
    import src.llm as llm
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: {
        "scores_par_phase": {"detection": 90, "confinement": 80, "eradication": 85, "recuperation": 75, "communication": 40},
        "commentaires": ["Inject 3 : silence face à la presse."]})
    r = evaluer(SCENARIO, JOURNAL)
    assert r["score_global"] == 74
    assert r["scores_par_phase"]["communication"] == 40


def test_prompt_contient_un_bareme_ancre():
    from src.agents.evaluateur import SYSTEM
    assert "80 à 100" in SYSTEM and "40 à 60" in SYSTEM and "0 à 20" in SYSTEM
    assert "Inject 3" in SYSTEM                       # commentaires qui citent l'inject


def test_evaluer_appelle_le_llm_a_temperature_zero(monkeypatch):
    import src.llm as llm
    vu = {}

    def faux(system, prompt, json_mode=False, temperature=None):
        vu["t"] = temperature
        return {"scores_par_phase": {"detection": 50}, "commentaires": ["x"]}
    monkeypatch.setattr(llm, "call_llm", faux)
    evaluer(SCENARIO, JOURNAL)
    assert vu["t"] == 0.0
