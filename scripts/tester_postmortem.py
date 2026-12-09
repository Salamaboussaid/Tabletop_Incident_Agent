"""Génère un rapport post-mortem à partir des données de test.
Usage :
  python scripts/tester_postmortem.py --sans-llm   # sections de secours, sans clé API
  python scripts/tester_postmortem.py              # avec Gemini
Le rapport est écrit dans outputs/postmortem_test.md
"""
import json, os, sys
sys.path.insert(0, ".")
from src.agents.postmortem import rediger_postmortem

lire = lambda f: json.load(open(f"data/test/{f}", encoding="utf-8"))
state = {"scenario": lire("scenario_test.json"), "journal": lire("journal_test.json"),
         "evaluation": lire("evaluation_test.json"), "postmortem_md": None}
md = rediger_postmortem(state, utiliser_llm="--sans-llm" not in sys.argv)
os.makedirs("outputs", exist_ok=True)
open("outputs/postmortem_test.md", "w", encoding="utf-8").write(md)
print(md)
