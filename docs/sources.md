# Sources ouvertes du RAG

Toutes les sources sont publiques. Compléter la colonne « Date d'accès » au téléchargement.

| Fichier (`data/raw/`) | Titre | Organisme | Version / date | Page officielle | Utilité dans le projet | Date d'accès |
|---|---|---|---|---|---|---|
| nist_sp_800-61r3.pdf | Incident Response Recommendations and Considerations for Cybersecurity Risk Management: A CSF 2.0 Community Profile | NIST | Rev. 3, avril 2025 (remplace la Rev. 2 de 2012) | https://csrc.nist.gov/pubs/sp/800/61/r3/final | Phases de réponse à incident, grille de l'Évaluateur | |
| nist_sp_800-84.pdf | Guide to Test, Training, and Exercise Programs for IT Plans and Capabilities | NIST | SP 800-84 (2006) | https://csrc.nist.gov/publications (chercher « SP 800-84 ») | Conception des exercices tabletop et des injects | |
| cisa_ctep_it_sector.docx (puis converti en .pdf) | CISA Tabletop Exercise Package – Information Technology Sector (Situation Manual) | CISA | Mis à jour juin 2024 | https://www.cisa.gov/cisa-tabletop-exercises-packages | Exemple de scénario et de structure d'inject | |
| enisa_threat_landscape_2025.pdf | ENISA Threat Landscape 2025 | ENISA | Octobre 2025 | https://www.enisa.europa.eu/publications/enisa-threat-landscape-2025 | Réalisme des scénarios (ransomware, phishing) | |
| enisa_threat_landscape_2026.pdf | ENISA Threat Landscape 2026 | ENISA | Septembre 2026 | https://www.enisa.europa.eu/publications/enisa-threat-landscape-2026 | Édition la plus récente (à télécharger depuis la page) | |

## Note de version
NIST SP 800-61 Rev. 3 est alignée sur le CSF 2.0 (Govern, Identify, Protect, Detect, Respond, Recover). Citer la révision exacte dans le rapport.

## Remarque
Les manuels CISA sont en `.docx`. Le RAG lit désormais les `.docx` directement (`src/rag.py`, fonction `pages_docx`) : il suffit de
déposer `cisa_ctep_it_sector.docx` dans `data/raw/` puis de relancer `python -m src.rag ingest` (les PDF déjà indexés sont ignorés).
Un `.docx` n'a pas de pages fixes : le champ « page » correspond à un bloc d'environ 3 000 caractères.
