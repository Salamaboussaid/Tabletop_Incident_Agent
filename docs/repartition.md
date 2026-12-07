# Répartition des tâches

Personne A : CHAABAN Malika
Personne B : BOUSSAID Salama

| # | Qui | Tâche | Branche |
|---|---|---|---|
| 1 | A + B | Cadrage, validation du contrat JSON, premier push | main |
| 2 | B | Collecte des sources ouvertes (data/raw, docs/sources.md) | feat/data-sources |
| 3 | A | RAG (ingest, search) | feat/rag |
| 3 | B | Données de test JSON | feat/test-data |
| 4 | A | Agent Générateur-Scénario | feat/generateur |
| 4 | B | Agent Évaluateur-Temps | feat/evaluateur |
| 5 | A | Agent Simulateur-Décisions | feat/simulateur |
| 5 | B | Agent Rédacteur-Post-Mortem | feat/postmortem |
| 6 | A | Orchestrateur | feat/orchestrateur |
| 6 | B | Interface Streamlit | feat/ui |
| 7 | A + B | Intégration | main |
| 8 | A + B | Tests (3 à 5 simulations) | fix/prompts |
| 9 | A / B | Rapport, README, présentation | docs/... |
| 10 | A + B | Démo et répétition | main |

Règles : une branche par tâche, Pull Request relue par l'autre, `git pull origin main` avant chaque session.
