"""Télécharge les sources ouvertes dans data/raw/.
Usage : python scripts/download_sources.py
Les fichiers qui échouent sont listés avec leur page officielle : les télécharger à la main.
Les .docx de la CISA sont lus tels quels par le RAG (pas de conversion en PDF nécessaire).
"""
import os
import urllib.request

RAW = "data/raw"
HEADERS = {"User-Agent": "Mozilla/5.0 (projet etudiant tabletop)"}

SOURCES = [
    ("nist_sp_800-61r3.pdf",
     "https://nvlpubs.nist.gov/nistpubs/specialpublications/nist.sp.800-61r3.pdf",
     "https://csrc.nist.gov/pubs/sp/800/61/r3/final"),
    ("nist_sp_800-84.pdf",
     "https://nvlpubs.nist.gov/nistpubs/Legacy/SP/nistspecialpublication800-84.pdf",
     "https://csrc.nist.gov/publications (chercher SP 800-84)"),
    ("cisa_ctep_it_sector.docx",
     "https://www.cisa.gov/sites/default/files/2025-01/Information-Technology-CTEP-Situation-Manual-062024-508.docx",
     "https://www.cisa.gov/cisa-tabletop-exercises-packages"),
    ("enisa_threat_landscape_2025.pdf",
     "https://www.enisa.europa.eu/sites/default/files/2025-11/ENISA%20Threat%20Landscape%202025.pdf",
     "https://www.enisa.europa.eu/publications/enisa-threat-landscape-2025"),
]
MANUEL = [("enisa_threat_landscape_2026.pdf", "https://www.enisa.europa.eu/publications/enisa-threat-landscape-2026")]


def main():
    os.makedirs(RAW, exist_ok=True)
    echecs = []
    for nom, url, page in SOURCES:
        dest = os.path.join(RAW, nom)
        if os.path.exists(dest):
            print(f"[deja la] {nom}")
            continue
        try:
            req = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
                f.write(r.read())
            print(f"[ok] {nom} ({os.path.getsize(dest) // 1024} Ko)")
        except Exception as e:
            print(f"[echec] {nom} : {e}")
            echecs.append((nom, page))
    print("\nA telecharger a la main :")
    for nom, page in echecs + MANUEL:
        print(f"  - {nom} -> {page}")


if __name__ == "__main__":
    main()
