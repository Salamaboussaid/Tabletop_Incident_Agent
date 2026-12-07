# Cadrage du projet (à valider à deux)

## Périmètre
| Élément | Choix |
|---|---|
| Types d'incident | Ransomware ; phishing / compromission de compte |
| Secteur | Santé (hôpital ou clinique) |
| Taille de l'organisation | Environ 200 employés |
| Difficultés | facile (5-6 injects), moyenne (6-8), difficile (8+, informations contradictoires) |
| Rôles joués | RSSI, SOC, direction, communication |
| Phases d'évaluation | detection, confinement, eradication, recuperation, communication |

## Règles
- Usage défensif uniquement : aucun code d'attaque, aucune commande d'exploitation.
- Les IOC sont fictifs (domaines en `.example`, IP de documentation `192.0.2.x`).
- Le format des données est défini dans `docs/contrat_json.md` ; toute modification se discute à deux.

## Validation
- [ ] Personne A a relu et validé
- [ ] Personne B a relu et validé
- [ ] `docs/contrat_json.md` validé par les deux
- [ ] `docs/repartition.md` rempli avec les prénoms
