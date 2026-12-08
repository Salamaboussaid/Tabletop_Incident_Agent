"""Teste l'Évaluateur avec les données de test.
Usage :
  python scripts/tester_evaluateur.py --sans-llm   # métriques seulement, sans clé API
  python scripts/tester_evaluateur.py              # avec Gemini (GEMINI_API_KEY dans .env)
"""
import json, sys
sys.path.insert(0, ".")
from src.agents.evaluateur import evaluer

scenario = json.load(open("data/test/scenario_test.json", encoding="utf-8"))
journal = json.load(open("data/test/journal_test.json", encoding="utf-8"))
res = evaluer(scenario, journal, utiliser_llm="--sans-llm" not in sys.argv)
print(json.dumps(res, ensure_ascii=False, indent=2))
