import json
from src.agents.postmortem import (construire_chronologie, construire_indicateurs, format_duree,
                                   rediger_postmortem, sections_de_secours)

lire = lambda f: json.load(open(f"data/test/{f}", encoding="utf-8"))
STATE = {"scenario": lire("scenario_test.json"), "journal": lire("journal_test.json"),
         "evaluation": lire("evaluation_test.json"), "postmortem_md": None}
TITRES = ["## 1. Résumé", "## 2. Chronologie", "## 3. Indicateurs de réponse", "## 4. Points forts",
          "## 5. Lacunes", "## 6. Recommandations", "## 7. Leçons apprises"]


def test_format_duree():
    assert format_duree(90) == "1 min 30 s"
    assert format_duree(45) == "45 s"
    assert format_duree(None) == "non atteint"


def test_chronologie_contient_tous_les_injects():
    c = construire_chronologie(STATE["scenario"], STATE["journal"])
    assert len(c.splitlines()) == 2 + 7
    assert "aggravee" in c


def test_indicateurs():
    t = construire_indicateurs(STATE["evaluation"])
    assert "1 min 30 s" in t and "75" in t
    assert "non disponible" in construire_indicateurs(None)


def test_rapport_sans_llm_a_toutes_les_sections():
    md = rediger_postmortem(STATE, utiliser_llm=False)
    for t in TITRES:
        assert t in md
    assert "Inject 3" in md  # la décision aggravante est signalée comme lacune


def test_secours_signale_phase_faible():
    s = sections_de_secours(STATE)
    assert any("Communication" in x for x in s["lacunes"])


def test_rapport_avec_llm_simule(monkeypatch):
    import src.llm as llm
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: {
        "resume": "Résumé test.", "points_forts": ["A"], "lacunes": ["B"],
        "recommandations": ["C"], "lecons_apprises": ["D"]})
    md = rediger_postmortem(STATE)
    assert "Résumé test." in md and "- C" in md


def test_llm_en_echec_utilise_le_secours(monkeypatch):
    import src.llm as llm

    def boom(*a, **k):
        raise RuntimeError("quota")
    monkeypatch.setattr(llm, "call_llm", boom)
    md = rediger_postmortem(STATE)
    assert "sections de secours" in md and "## 5. Lacunes" in md


def test_llm_reponse_incomplete_utilise_le_secours(monkeypatch):
    import src.llm as llm
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: {"resume": "x"})
    assert "sections de secours" in rediger_postmortem(STATE)


def test_evaluation_absente():
    st = {**STATE, "evaluation": None}
    md = rediger_postmortem(st, utiliser_llm=False)
    assert "Évaluation non disponible" in md


def _sections(**k):
    base = {"resume": "Résumé test.", "points_forts": ["A"], "lacunes": ["B"],
            "recommandations": ["Détection : C"], "lecons_apprises": ["D"]}
    return {**base, **k}


def test_nombres_inventes_detectes():
    from src.agents.postmortem import nombres_inventes
    assert nombres_inventes(_sections(resume="Inject 3 et 90 s, score 75/100."), STATE) == []
    assert nombres_inventes(_sections(resume="Réponse en 4242 s."), STATE) == ["4242"]


def test_llm_nombre_invente_puis_corrige(monkeypatch):
    import src.llm as llm
    appels = []

    def faux(system, prompt, json_mode=False, temperature=None):
        appels.append(prompt)
        return _sections(resume="Réponse en 4242 s.") if len(appels) == 1 else _sections(resume="Résumé corrigé.")
    monkeypatch.setattr(llm, "call_llm", faux)
    md = rediger_postmortem(STATE)
    assert len(appels) == 2 and "corrections" in appels[1] and "4242" in appels[1]
    assert "Résumé corrigé." in md and "sections de secours" not in md


def test_llm_nombre_invente_toujours_utilise_le_secours(monkeypatch):
    import src.llm as llm
    monkeypatch.setattr(llm, "call_llm", lambda *a, **k: _sections(resume="Réponse en 4242 s."))
    md = rediger_postmortem(STATE)
    assert "sections de secours" in md and "Réponse en 4242 s." not in md
