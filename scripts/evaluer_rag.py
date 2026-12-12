"""Mesure la pertinence de la recherche documentaire (RAG) sur un jeu de questions de référence.

Pour chaque question de data/test/rag_questions.json, on interroge le RAG et on regarde si l'un des k premiers
morceaux provient du bon document ET contient au moins un des mots-clés attendus.
  - hit@k : part des questions pour lesquelles un morceau pertinent figure dans les k premiers ;
  - MRR   : moyenne de 1/rang du premier morceau pertinent (0 si aucun).

Usage (nécessite GEMINI_API_KEY et l'indexation faite : python -m src.rag ingest) :
  python scripts/evaluer_rag.py            # k = 4 (valeur par défaut du RAG)
  python scripts/evaluer_rag.py --k 3 --sortie docs/resultats_rag.md
"""
import argparse
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def est_pertinent(resultat: dict, attendu: dict) -> bool:
    """Bon document (le nom de fichier contient `source`) et au moins un mot-clé dans le texte."""
    if attendu["source"].lower() not in resultat["source"].lower():
        return False
    texte = resultat["text"].lower()
    return any(m.lower() in texte for m in attendu["mots_cles"])


def evaluer(questions: list, chercher, k: int = 4) -> dict:
    """`chercher(question, k)` renvoie [{'text', 'source', 'page'}, ...] (src.rag.search)."""
    details, hits, rr = [], 0, 0.0
    for q in questions:
        rang = next((i for i, r in enumerate(chercher(q["question"], k), start=1) if est_pertinent(r, q)), None)
        hits += rang is not None
        rr += 1 / rang if rang else 0.0
        details.append({"question": q["question"], "source": q["source"], "rang": rang})
    n = len(questions) or 1
    return {"k": k, "n": len(questions), "hit_at_k": round(hits / n, 2), "mrr": round(rr / n, 2), "details": details}


def ecrire(res: dict, sortie: Path) -> None:
    L = ["# Pertinence de la recherche documentaire (RAG)", "",
         f"Date : {datetime.now():%Y-%m-%d %H:%M} — {res['n']} questions, k = {res['k']}", "",
         f"- **hit@{res['k']}** : {res['hit_at_k']:.0%}", f"- **MRR** : {res['mrr']}", "",
         "| Question | Document attendu | Rang du 1er morceau pertinent |", "|---|---|---|"]
    L += [f"| {d['question']} | {d['source']} | {d['rang'] or 'absent'} |" for d in res["details"]]
    sortie.parent.mkdir(parents=True, exist_ok=True)
    sortie.write_text("\n".join(L) + "\n", encoding="utf-8")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--k", type=int, default=4)
    ap.add_argument("--questions", default="data/test/rag_questions.json")
    ap.add_argument("--sortie", default="docs/resultats_rag.md")
    a = ap.parse_args()
    from src.rag import search
    questions = json.loads((ROOT / a.questions).read_text(encoding="utf-8"))
    res = evaluer(questions, search, a.k)
    ecrire(res, ROOT / a.sortie)
    print(f"hit@{res['k']} = {res['hit_at_k']:.0%}   MRR = {res['mrr']}   -> {a.sortie}")
