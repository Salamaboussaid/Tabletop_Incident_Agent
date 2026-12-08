"""Agent Générateur-Scénario : produit le `scenario` du contrat JSON (docs/contrat_json.md)."""
import re
import sys

from src.llm import generate_json
from src.rag import search
from src.schemas import Scenario

# --- Choix du cadrage (docs/cadrage.md) ---
SECTEUR = "Santé (hôpital ou clinique)"
TAILLE = "Environ 200 employés"
TYPES = {"ransomware": "ransomware", "phishing": "phishing / compromission de compte"}
NB_INJECTS = {"facile": (5, 6), "moyenne": (6, 8), "difficile": (8, 99)}
CONSIGNE_DIFFICULTE = {
    "facile": "5 à 6 injects",
    "moyenne": "6 à 8 injects",
    "difficile": "au moins 8 injects, avec des informations contradictoires",
}

SYSTEM = f"""Tu conçois des scénarios d'exercices tabletop de réponse à incident, à usage DÉFENSIF uniquement.
Règles :
- Tout est fictif et narratif : aucun code d'attaque, aucune commande, aucun détail d'exploitation.
- Les IOC sont fictifs : domaines en .example uniquement, adresses IP de documentation 192.0.2.x uniquement.
- Le scénario se déroule dans : {SECTEUR}, {TAILLE}.
- Rôles joués, à utiliser dans parties_prenantes : RSSI, SOC, direction, communication.
- Chaque inject a une phase_nist parmi : detection, confinement, eradication, recuperation, communication.
- heure_simulee au format T+HH:MM, croissante, le premier inject à T+00:00.
- Les injects se suivent de façon chronologique et cohérente.
- Appuie-toi sur les extraits de référence fournis (NIST, CISA, ENISA).
- Rédige en français."""

# --- Vérifications des règles du cadrage ---
IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
DOMAINE_REEL = re.compile(
    r"\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|io|ru|cn|info|biz|xyz|top|fr|ma|eu|gov|edu)\b", re.I)
INTERDITS = ["```", "powershell -", "cmd /c", "chmod ", "curl ", "wget ", "base64 -d", "sudo "]


def _minutes(heure):
    m = re.fullmatch(r"T\+(\d{2}):(\d{2})", heure.strip())
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


def verifier(s, difficulte):
    """Renvoie la liste des écarts au cadrage (liste vide = scénario valide)."""
    erreurs = []
    lo, hi = NB_INJECTS[difficulte]
    n = len(s.injects)
    if not lo <= n <= hi:
        erreurs.append(f"{n} injects au lieu de {CONSIGNE_DIFFICULTE[difficulte]}")
    if [i.id for i in s.injects] != list(range(1, n + 1)):
        erreurs.append("les id des injects doivent valoir 1, 2, 3...")
    minutes = [_minutes(i.heure_simulee) for i in s.injects]
    if None in minutes:
        erreurs.append("heure_simulee doit avoir le format T+HH:MM")
    elif minutes:
        if minutes[0] != 0:
            erreurs.append("le premier inject doit être à T+00:00")
        if minutes != sorted(minutes):
            erreurs.append("les heures doivent être croissantes")
    texte = " ".join([s.contexte, *s.actifs_touches, *s.ioc_fictifs,
                      *[i.description for i in s.injects]])
    for ip in IP.findall(texte):
        if not ip.startswith("192.0.2."):
            erreurs.append(f"IP non fictive : {ip} (utiliser 192.0.2.x)")
    if DOMAINE_REEL.search(texte):
        erreurs.append("domaine non fictif : utiliser uniquement .example")
    bas = texte.lower()
    for mot in INTERDITS:
        if mot in bas:
            erreurs.append(f"contenu offensif ou commande interdit : {mot!r}")
    return erreurs


def _extraits_rag(type_incident):
    """Cherche dans les sources ouvertes de quoi ancrer le scénario."""
    sujet = {"ransomware": "ransomware", "phishing": "phishing account compromise"}[type_incident]
    requetes = [
        f"{sujet} incident response detection containment eradication recovery",
        "tabletop exercise injects design",
        f"{sujet} threat landscape healthcare",
        "communication with stakeholders during an incident",
    ]
    vus, blocs = set(), []
    for q in requetes:
        for r in search(q, k=3):
            cle = (r["source"], r["page"], r["text"][:60])
            if cle not in vus:
                vus.add(cle)
                blocs.append(f"[{r['source']} p.{r['page']}] {r['text']}")
    return "\n\n".join(blocs)


def generer_scenario(type_incident, difficulte, essais=3):
    if type_incident not in TYPES:
        raise ValueError(f"type_incident doit être l'un de {list(TYPES)} (cadrage)")
    if difficulte not in NB_INJECTS:
        raise ValueError(f"difficulte doit être l'une de {list(NB_INJECTS)}")
    extraits = _extraits_rag(type_incident)
    erreurs = []
    for essai in range(1, essais + 1):
        prompt = (
            f"Type d'incident : {TYPES[type_incident]}\n"
            f"Difficulté : {difficulte} ({CONSIGNE_DIFFICULTE[difficulte]})\n\n"
            f"Extraits de référence :\n{extraits}\n\n"
            "Génère le scénario."
        )
        if erreurs:
            prompt += "\n\nLa version précédente avait ces problèmes, corrige-les :\n- " + "\n- ".join(erreurs)
        scenario = generate_json(SYSTEM, prompt, Scenario, temperature=0.8)
        # Les valeurs du cadrage sont imposées, pas laissées au modèle
        scenario = scenario.model_copy(update={
            "type_incident": type_incident, "difficulte": difficulte,
            "secteur": SECTEUR, "taille_organisation": TAILLE,
        })
        erreurs = verifier(scenario, difficulte)
        if not erreurs:
            return scenario
        print(f"  Essai {essai} : {len(erreurs)} problème(s) : {erreurs}")
    raise RuntimeError(f"Scénario non conforme au cadrage après {essais} essais : {erreurs}")


if __name__ == "__main__":
    # python -m src.generateur ransomware moyenne
    t = sys.argv[1] if len(sys.argv) > 1 else "ransomware"
    d = sys.argv[2] if len(sys.argv) > 2 else "moyenne"
    print(generer_scenario(t, d).model_dump_json(indent=2))