"""Tests du Simulateur-Décisions sans Gemini : modèle et recherche remplacés par des fonctions factices."""
import src.simulateur as sim
from src.schemas import EtatSimulation, Inject, Scenario


def etat(n=2):
    injects = [Inject(id=i + 1, heure_simulee=f"T+00:{i * 10:02d}", description=f"Inject {i + 1}",
                      phase_nist="detection" if i == 0 else "confinement", parties_prenantes=["RSSI"]) for i in range(n)]
    sc = Scenario(titre="T", type_incident="ransomware", secteur="s", taille_organisation="t", difficulte="facile",
                  contexte="Contexte.", actifs_touches=[], ioc_fictifs=[], injects=injects)
    return EtatSimulation(scenario=sc)


def brancher(monkeypatch, gravite="contenue"):
    vus = {"prompts": [], "requetes": []}
    monkeypatch.setattr(sim, "search", lambda q, k=2: vus["requetes"].append(q) or [{"source": "nist.pdf", "page": 7, "text": "Bonne pratique."}])

    def faux(system, prompt, schema, temperature=0.7, retries=5):
        vus["prompts"].append((prompt, temperature))
        return sim.Consequence(consequence="Conséquence.", gravite=gravite)
    monkeypatch.setattr(sim, "generate_json", faux)
    return vus


def test_decision_enregistree_avec_delai_et_gravite(monkeypatch):
    brancher(monkeypatch, "stable")
    e = etat()
    entree = sim.jouer_inject(e, e.scenario.injects[0], lambda inj: "On isole le poste et on alerte le RSSI.")
    assert entree.decision.startswith("On isole") and entree.gravite == "stable"
    assert entree.delai_s >= 0 and entree.presente_a and entree.decide_a
    assert e.journal == [entree]


def test_decision_absente_devient_aucune_decision(monkeypatch):
    brancher(monkeypatch)
    e = etat()
    assert sim.jouer_inject(e, e.scenario.injects[0], lambda inj: "   ").decision == "Aucune décision prise."


def test_historique_reinjecte_et_requete_par_phase(monkeypatch):
    vus = brancher(monkeypatch)
    e = etat()
    sim.jouer_inject(e, e.scenario.injects[0], lambda inj: "Première décision")
    sim.jouer_inject(e, e.scenario.injects[1], lambda inj: "Seconde décision")
    assert "(début de l'exercice)" in vus["prompts"][0][0]
    assert "Première décision" in vus["prompts"][1][0]               # Gemini n'a pas de mémoire : on la reconstitue
    assert vus["requetes"] == [sim.PHASE_RECHERCHE["detection"], sim.PHASE_RECHERCHE["confinement"]]
    assert vus["prompts"][0][1] == 0.6                               # température du Simulateur


def test_simulation_complete_parcourt_tous_les_injects(monkeypatch):
    brancher(monkeypatch)
    e = etat(3)
    affichages = []
    sim.jouer_simulation(e, lambda inj: "décision", afficher=lambda i: affichages.append(i.id),
                         afficher_resultat=lambda en: None)
    assert affichages == [1, 2, 3] and len(e.journal) == 3
