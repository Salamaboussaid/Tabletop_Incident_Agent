<div align="center">

# 🛡️ Tabletop Incident Agent

### Exercices tabletop de réponse à incident, animés par quatre agents d'IA générative

*Une crise fictive, des décisions chronométrées, une évaluation selon le NIST et un rapport post-mortem prêt à lire.*

<br>

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Gemini-LLM-8E75B2?style=for-the-badge&logo=googlegemini&logoColor=white)
![ChromaDB](https://img.shields.io/badge/ChromaDB-RAG-FF6F61?style=for-the-badge)
![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Pydantic](https://img.shields.io/badge/Pydantic-contrat_JSON-E92063?style=for-the-badge&logo=pydantic&logoColor=white)
![Pytest](https://img.shields.io/badge/pytest-tests-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

![Usage](https://img.shields.io/badge/usage-défensif_uniquement-2E7D4F?style=flat-square)
![Référentiels](https://img.shields.io/badge/référentiels-NIST_·_CISA_·_ENISA-2F6DB5?style=flat-square)
![Contexte](https://img.shields.io/badge/Master_2-IA_générative_&_agentique-B5472F?style=flat-square)

<br>

[Présentation](#-présentation) •
[Les agents](#-les-quatre-agents) •
[Architecture](#-architecture) •
[Installation](#-installation) •
[Utilisation](#-utilisation) •
[Tests](#-tests) •
[Structure](#-structure-du-projet) •
[Équipe](#-équipe)

</div>

---

## 📌 Présentation

Un **exercice tabletop** entraîne une équipe à réagir à une cyberattaque **sans rien attaquer** : un animateur présente une crise sous forme d'événements successifs, les *injects*, et les participants annoncent leurs décisions.

Ce projet **automatise l'animateur**. Il génère une crise réaliste, la fait vivre inject par inject, mesure les temps de réaction, note les décisions selon les phases du NIST, puis rédige le retour d'expérience.

> [!IMPORTANT]
> **Usage exclusivement défensif.** Tout est fictif : domaines en `.example`, adresses IP de documentation `192.0.2.x`, aucun code d'attaque et aucune commande d'exploitation. Ces règles sont imposées dans les consignes **et** vérifiées automatiquement par le programme.

<table>
<tr>
<td width="33%" valign="top">

**🎯 Cadrage**
- Ransomware
- Phishing / compromission de compte
- Hôpital ou clinique, ~200 employés

</td>
<td width="33%" valign="top">

**🎚️ Difficultés**
- 🟢 Facile : 5 à 6 injects
- 🟠 Moyenne : 6 à 8 injects
- 🔴 Difficile : 8 et plus, avec des informations contradictoires

</td>
<td width="33%" valign="top">

**👥 Rôles joués**
- RSSI
- SOC
- Direction
- Communication

</td>
</tr>
</table>

---

## 🤖 Les quatre agents

| | Agent | Fichier | Rôle | Sortie |
|:-:|---|---|---|---|
| 🎬 | **Générateur-Scénario** | `src/generateur.py` | Construit une crise cohérente à partir des référentiels, la vérifie et la corrige si besoin | `scenario` |
| 🎮 | **Simulateur-Décisions** | `src/simulateur.py` | Présente chaque inject, chronomètre la décision et en décrit les conséquences | `journal` horodaté |
| ⏱️ | **Évaluateur-Temps de réponse** | `src/agents/evaluateur.py` | Calcule les délais en Python et note chaque phase NIST de 0 à 100 | `evaluation` |
| 📝 | **Rédacteur-Post-Mortem** | `src/agents/postmortem.py` | Rédige le rapport de retour d'expérience à partir des seules données de l'exercice | `postmortem_md` |

Les cinq phases suivies sont : `detection` → `confinement` → `eradication` → `recuperation` → `communication`.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    U([👤 Équipe]) -->|type, difficulté| O{{⚙️ Orchestrateur}}

    subgraph AGENTS [" Agents "]
        direction LR
        G[🎬 Générateur] --> S[🎮 Simulateur] --> E[⏱️ Évaluateur] --> R[📝 Rédacteur]
    end

    O --> G
    U <-->|décisions| S

    subgraph RAG [" 📚 Module RAG "]
        D[(ChromaDB<br/>660 morceaux)]
    end
    G -. extraits sourcés .-> D
    S -. bonnes pratiques par phase .-> D

    LLM[[✨ Gemini]]
    G & S & E & R -. génération .-> LLM

    R --> J[(💾 outputs/simulation_*.json)]

    classDef agent fill:#FBE9E7,stroke:#B5472F,color:#222
    classDef rag fill:#E6F4EA,stroke:#2E7D4F,color:#222
    classDef llm fill:#E3EEFB,stroke:#2F6DB5,color:#222
    class G,S,E,R agent
    class D rag
    class LLM llm
```

Les agents ne s'appellent pas entre eux. Chacun complète un **état partagé** (`EtatSimulation`), dont la forme est fixée par un contrat JSON validé avec Pydantic :

```text
EtatSimulation
├── scenario        ← Générateur   (titre, contexte, IOC fictifs, injects)
├── journal         ← Simulateur   (décision, horodatages ISO 8601, délai, conséquence, gravité)
├── evaluation      ← Évaluateur   (temps de détection et de confinement, notes par phase)
└── postmortem_md   ← Rédacteur    (rapport en Markdown)
```

<details>
<summary><b>🔍 Pourquoi le RAG plutôt que le fine-tuning ?</b></summary>
<br>

| Critère | Prompting seul | Fine-tuning | **RAG** ✅ |
|---|---|---|---|
| Connaissances | Celles du pré-entraînement | Figées dans les poids | **Externes et modifiables** |
| Coût | Très faible | Élevé (données, GPU) | **Modéré, sans réentraînement** |
| Traçabilité | Aucune | Aucune | **Source et page citées** |
| Mise à jour | Limitée au contexte | Réentraînement | **Ajouter un PDF suffit** |

Les scénarios et les évaluations doivent suivre des guides précis. Le RAG permet de s'appuyer sur ces guides et de citer le passage utilisé, sans modifier le modèle.

</details>

<details>
<summary><b>🧩 Comment chaque agent garde le contrôle sur le modèle</b></summary>
<br>

- **Générateur :** c'est une boucle *générer → vérifier → corriger*. Le programme refuse les IP réelles, les domaines réels, les commandes, un nombre d'injects incorrect ou une chronologie incohérente. Les erreurs sont renvoyées au modèle, et l'agent abandonne après 3 essais. Le secteur, la taille, le type et la difficulté sont réimposés après la génération.
- **Simulateur :** Gemini n'a pas de mémoire. L'historique des décisions est donc reconstitué et renvoyé à chaque appel. La gravité est limitée à une liste fermée : `contenue`, `stable` ou `aggravee`. Une absence de réponse est enregistrée comme « Aucune décision prise. ».
- **Évaluateur :** les temps sont calculés en Python, de façon exacte et reproductible. Seules les notes qualitatives viennent du modèle, et elles sont ensuite bornées.
- **Rédacteur :** la chronologie et les indicateurs sont construits à partir des données. Les parties rédigées sont validées, et un rapport de secours est produit si l'appel au modèle échoue.

</details>

---

## 🚀 Installation

```bash
# 1. Cloner le dépôt
git clone https://github.com/Salamaboussaid/Tabletop_Incident_Agent.git
cd Tabletop_Incident_Agent

# 2. Créer un environnement virtuel (recommandé)
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate

# 3. Installer les dépendances
pip install -r requirements.txt

# 4. Configurer la clé API
cp .env.example .env             # puis renseigner GEMINI_API_KEY
```

<details>
<summary><b>⚙️ Variables du fichier <code>.env</code></b></summary>
<br>

| Variable | Valeur par défaut | Rôle |
|---|---|---|
| `GEMINI_API_KEY` | — | Clé d'accès à l'API Gemini |
| `GEMINI_MODEL` | `gemini-3.5-flash-lite` | Modèle de génération |
| `GEMINI_EMBED_MODEL` | `gemini-embedding-001` | Modèle d'embedding du RAG |
| `TABLETOP_DEMO` | *(absente)* | `1` force le mode démo, sans appel à l'API |

</details>

> [!TIP]
> **Pas de clé API ?** L'interface fonctionne quand même en **mode démo** : des agents à règles simples remplacent Gemini. C'est pratique pour une première prise en main ou une présentation hors ligne.

---

## 🎮 Utilisation

### 1️⃣ Indexer les référentiels (une seule fois)

```bash
python -m src.rag ingest
python -m src.rag search "ransomware containment steps"
```

Les PDF de `data/raw/` sont découpés en morceaux de 1 200 caractères, qui se chevauchent sur 200 caractères. Ils sont vectorisés puis stockés dans `data/chroma/`. Si l'indexation est interrompue, on peut la relancer sans créer de doublons.

### 2️⃣ Lancer l'interface web

```bash
streamlit run app/streamlit_app.py
```

L'interface propose une **bibliothèque d'exercices prêts à jouer** ou la génération d'un nouveau scénario. Elle suggère des actions pour chaque phase et affiche :
- le rapport post-mortem ;
- la chronologie ;
- le journal sous forme de tableau ;
- les données JSON.

Un onglet **Historique** conserve les exercices précédents.

### 3️⃣ Ou tout faire en ligne de commande

```bash
python -m src.generateur ransomware moyenne                       # générer un scénario seul
python -m src.orchestrateur --type phishing --difficulte facile   # exercice complet en console
```

L'état complet est enregistré dans `outputs/simulation_AAAAMMJJ_HHMMSS.json`. On peut ensuite le rejouer, le comparer à d'autres exercices ou le réévaluer.

---

## 🧪 Tests

```bash
python -m pytest tests/ -v
```

Les tests unitaires **n'appellent pas Gemini** : le modèle et la recherche sont remplacés par des fonctions factices. Ils sont donc gratuits, rapides et reproductibles.

| Fichier | Ce qu'il démontre |
|---|---|
| `test_rag.py` | Le découpage et le rôle du chevauchement, la lecture des `.docx` (manuels CISA), une recherche qui cite sa source, une indexation relançable sans doublons et le calcul de hit@k / MRR |
| `test_generateur.py` | La détection des contenus hors cadrage, la boucle de correction, l'arrêt après 3 essais, le cadrage réimposé |
| `test_simulateur.py` | La mesure du délai, la décision absente, l'historique réinjecté, la requête RAG adaptée à la phase et la gravité contrôlée |
| `test_orchestrateur.py` | L'ordre des agents, l'état sauvegardé puis rechargé et l'arrêt propre sur une demande hors cadrage |
| `test_evaluateur.py` · `test_postmortem.py` | Les métriques de temps, le barème du prompt, les notes bornées, et un rapport complet où tout nombre inventé est détecté puis corrigé ou remplacé par le secours |
| `test_backend.py` · `test_ui.py` · `test_campagne.py` | Le mode démo, la bibliothèque d'exercices, la campagne de simulations et sa mesure de stabilité |

Une **campagne de simulations** fait jouer des équipes fictives de niveau bon, moyen ou faible, puis vérifie que les scores les distinguent bien. Le guide détaillé se trouve dans [`docs/guide_tests.md`](docs/guide_tests.md).

```bash
python scripts/campagne_tests.py              # 5 simulations
python scripts/campagne_tests.py --repeat 3   # mesure la stabilité des notes (moyenne, écart-type)
python scripts/evaluer_rag.py                 # pertinence de la recherche documentaire (hit@k, MRR)
```

---

## 📚 Sources documentaires

| Document | Organisme | Apport |
|---|---|---|
| [SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final) | NIST | Phases de réponse à incident et grille d'évaluation |
| [SP 800-84](https://csrc.nist.gov/publications) | NIST | Conception d'exercices et d'injects |
| [Threat Landscape 2025](https://www.enisa.europa.eu/publications/enisa-threat-landscape-2025) | ENISA | Réalisme des menaces (ransomware, phishing) |
| [Tabletop Exercise Packages](https://www.cisa.gov/cisa-tabletop-exercises-packages) | CISA | Structure de scénario *(`.docx` à déposer dans `data/raw/`, lu directement par le RAG)* |

Le détail des versions et des dates d'accès se trouve dans [`docs/sources.md`](docs/sources.md).

---

## 🗂️ Structure du projet

```text
Tabletop_Incident_Agent/
├── 📂 app/                     Interface Streamlit
│   ├── streamlit_app.py        pages, onglets, graphiques
│   ├── backend.py              liaison avec les agents, mode démo
│   └── theme.py                couleurs et styles
├── 📂 src/
│   ├── schemas.py              contrat JSON (Pydantic)
│   ├── llm.py                  accès à Gemini, réessais, sortie JSON validée
│   ├── rag.py                  indexation et recherche (ChromaDB)
│   ├── generateur.py           🎬 agent Générateur-Scénario
│   ├── simulateur.py           🎮 agent Simulateur-Décisions
│   ├── orchestrateur.py        ⚙️ enchaînement et sauvegarde
│   └── 📂 agents/
│       ├── evaluateur.py       ⏱️ agent Évaluateur-Temps de réponse
│       └── postmortem.py       📝 agent Rédacteur-Post-Mortem
├── 📂 data/
│   ├── raw/                    PDF des référentiels
│   ├── scenarios/              bibliothèque d'exercices
│   └── test/                   données de test JSON
├── 📂 docs/                    cadrage, contrat JSON, sources, guide et résultats des tests
├── 📂 scripts/                 téléchargement des sources, campagne de tests, vérifications
├── 📂 tests/                   tests pytest
├── .env.example
└── requirements.txt
```

---

## 🎓 Lien avec le cours

Le projet **n'entraîne aucun modèle**. Il met en œuvre la partie *IA agentique* du module d'IA générative, qui couvre le RAG, les outils et les agents.

| Notion du cours | Où on la retrouve |
|---|---|
| Génération autorégressive, température | Les appels à Gemini (0,8 pour la diversité des scénarios, 0,6 pour les conséquences) |
| Génération conditionnelle p(x \| c) | La consigne système, le prompt et les extraits du RAG |
| Embeddings et similarité | La recherche sémantique dans ChromaDB |
| Hallucinations : prompt, RAG, contrôle | La consigne défensive, les sources citées et le vérificateur automatique |
| Analogie générateur / discriminateur (GAN) | La boucle *générer → vérifier → corriger*, avec des règles fixes et sans apprentissage |

---

## 👩‍💻 Équipe

<table>
<tr>
<td align="center" width="50%">
<b>CHAABAN Malika</b><br>
<sub>RAG · Générateur · Simulateur · Orchestrateur · Environnement</sub>
</td>
<td align="center" width="50%">
<b>BOUSSAID Salama</b><br>
<sub>Cadrage · Sources · Évaluateur · Post-Mortem · Interface</sub>
</td>
</tr>
</table>

<div align="center">
<br>
<sub>Projet de Master 2 Data Science & IA : IA générative et agentique</sub><br>
<sub>⚠️ Outil pédagogique : les scénarios sont fictifs et ne remplacent pas un plan de réponse à incident validé.</sub>
</div>
