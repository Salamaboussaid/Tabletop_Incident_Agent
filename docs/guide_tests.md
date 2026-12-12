# Guide de l'étape 8 : tests et correction des prompts

## Répartition
- **A** : vérifie les scénarios (cohérence, respect du cadrage) et les conséquences du Simulateur.
- **B** : vérifie les scores, les temps et le rapport (`scripts/campagne_tests.py` fait la plus grande partie).

## 1. Lancer la campagne
```bash
python scripts/campagne_tests.py                  # 5 simulations (plan par défaut)
python scripts/campagne_tests.py --plan phishing_banque:bon,phishing_banque:faible
```
Chaque simulation est jouée par une équipe fictive de niveau `bon`, `moyen` ou `faible` (décisions précises, vagues ou
inexistantes, avec des délais différents). Le résultat est écrit dans `docs/resultats_tests.md`, et les états complets dans
`outputs/` (non versionné).

- **Stabilité des notes** : `python scripts/campagne_tests.py --repeat 3` rejoue chaque couple 3 fois et ajoute au résultat un
  tableau moyenne / écart-type / min-max. Un écart-type supérieur à 10 déclenche un avertissement (notes instables : voir le
  barème du prompt de l'Évaluateur). Les notes sont déjà demandées à température 0 pour limiter cette variabilité.
- **Pertinence du RAG** : `python scripts/evaluer_rag.py` mesure hit@k et MRR sur `data/test/rag_questions.json` (10 questions
  de référence) et écrit `docs/resultats_rag.md`. À lancer après `python -m src.rag ingest`.
- **Sans clé Gemini** (mode démo) : les temps et le rapport sont vérifiés, mais pas les notes qualitatives.
- **Avec clé Gemini** (mode réel) : les agents de A et les tiens sont utilisés. Une campagne de 5 simulations fait environ
  60 à 70 appels : si le quota gratuit est atteint, lance moins de simulations à la fois avec `--plan`.

## 2. Ce que le script vérifie
| Contrôle | Détail |
|---|---|
| Contrat | champs de l'évaluation présents, notes entre 0 et 100, score global = moyenne des notes |
| Temps | détection, confinement, total, nombre de décisions aggravantes recalculés indépendamment |
| Rapport | 7 sections, une ligne de chronologie par décision, score cohérent, aucun texte parasite, aucune commande |
| Invention (avertissement) | nombres cités dans les sections rédigées qui n'existent pas dans les données |
| Cohérence | équipe `bon` : score au moins 20 points au-dessus de `faible`, et moins de décisions aggravantes |

## 3. Lecture manuelle (à faire à la main sur 2 rapports)
1. Le résumé correspond-il à ce qui s'est passé ?
2. Les points forts et les lacunes citent-ils les bons injects ?
3. Les recommandations sont-elles concrètes et rattachées à une phase ?
4. Les commentaires de l'Évaluateur sont-ils précis ou génériques ?
5. Une décision « On attend de voir » reçoit-elle bien une note basse ?

## 4. Corriger : symptôme → fichier à modifier
| Symptôme | Où corriger |
|---|---|
| Scores trop proches entre `bon` et `faible` | `SYSTEM` de `src/agents/evaluateur.py` : ajouter un barème ancré (ex. 80-100 = actions concrètes, qui et comment ; 40-60 = pertinent mais vague ; 0-20 = aucune action) |
| Note haute pour une phase sans action concrète | `src/agents/evaluateur.py` : exiger de justifier chaque note par un inject |
| Commentaires génériques | `src/agents/evaluateur.py` : « cite l'inject et la décision précise » |
| Nombres inventés dans le rapport | `SYSTEM` de `src/agents/postmortem.py` : renforcer « n'invente aucun chiffre » |
| Recommandations vagues | `SYSTEM` de `src/agents/postmortem.py` : une recommandation = une action + une phase |
| Le Simulateur aggrave la bonne équipe ou ménage la faible | `SYSTEM` de `src/simulateur.py` (A) |
| Scénario hors cadrage (IP réelle, trop court...) | `src/generateur.py` (A) |

## 5. Méthode
1. Lance la campagne et garde le résultat (`docs/resultats_tests.md` : « avant »).
2. Modifie **un seul prompt à la fois**.
3. Relance **le même plan** et compare avec « avant ».
4. Quand c'est mieux, sauvegarde la version et note le changement dans le rapport (ce que tu as modifié, pourquoi, effet).

```bash
git checkout main && git pull origin main
git checkout -b fix/prompts
# ... corrections, relances ...
git add docs/resultats_tests.md docs/guide_tests.md scripts/campagne_tests.py tests/test_campagne.py src
git status
git commit -m "test: campagne de simulations et correction des prompts"
git push -u origin fix/prompts
```
