import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st

from app import backend

st.set_page_config(page_title="Simulation tabletop", page_icon="🛡️", layout="wide")

PHASES = {"detection": "Détection", "confinement": "Confinement", "eradication": "Éradication",
          "recuperation": "Récupération", "communication": "Communication"}
TYPES = {"ransomware": "Ransomware", "phishing": "Phishing / compromission de compte",
         "fuite_donnees": "Fuite de données"}
CLES = ["phase", "state", "i", "presente", "erreur"]


def reinitialiser():
    for k in CLES:
        st.session_state.pop(k, None)


def duree(s):
    if s is None:
        return "non atteint"
    m, sec = divmod(int(round(s)), 60)
    return f"{m} min {sec:02d} s" if m else f"{sec} s"


def afficher_gravite(g, texte):
    {"contenue": st.success, "stable": st.info, "aggravee": st.error}.get(g, st.info)(texte)


st.session_state.setdefault("phase", "config")

# ---------- Barre latérale ----------
with st.sidebar:
    st.header("Simulation")
    st.caption("Exercice tabletop fictif et défensif : aucune attaque réelle.")
    for nom, val in backend.modes().items():
        st.write(f"**{nom}** : {val}")
    if st.session_state.get("state"):
        sc = st.session_state["state"]["scenario"]
        st.progress(min(st.session_state.get("i", 0) / len(sc["injects"]), 1.0),
                    text=f"Inject {min(st.session_state.get('i', 0) + 1, len(sc['injects']))} / {len(sc['injects'])}")
    if st.button("Nouvelle simulation", use_container_width=True):
        reinitialiser()
        st.rerun()

st.title("🛡️ Simulation d'exercice de réponse à incident")

if st.session_state.get("erreur"):
    st.error(st.session_state.pop("erreur"))

# ---------- Phase 1 : configuration ----------
if st.session_state["phase"] == "config":
    st.subheader("Configurer l'exercice")
    with st.form("config"):
        c1, c2 = st.columns(2)
        type_incident = c1.selectbox("Type d'incident", list(TYPES), format_func=TYPES.get)
        difficulte = c2.selectbox("Difficulté", ["facile", "moyenne", "difficile"], index=1)
        secteur = c1.text_input("Secteur", "santé")
        taille = c2.text_input("Taille de l'organisation", "Établissement d'environ 200 employés")
        lancer = st.form_submit_button("Générer le scénario", type="primary")
    if lancer:
        try:
            with st.spinner("Génération du scénario…"):
                scenario = backend.generer_scenario(type_incident, secteur, taille, difficulte)
            st.session_state.update(
                state={"scenario": scenario, "journal": [], "evaluation": None, "postmortem_md": None},
                i=0, presente=backend.now_iso(), phase="jeu")
        except Exception as e:
            st.session_state["erreur"] = f"Impossible de générer le scénario : {e}"
        st.rerun()

# ---------- Phase 2 : déroulement ----------
elif st.session_state["phase"] == "jeu":
    state, i = st.session_state["state"], st.session_state["i"]
    sc = state["scenario"]
    st.subheader(sc["titre"])
    with st.expander("Contexte de l'exercice", expanded=(i == 0)):
        st.write(sc["contexte"])
        st.write("**Actifs concernés :** " + ", ".join(sc["actifs_touches"]))
        st.caption("Indicateurs fictifs : " + " ; ".join(sc["ioc_fictifs"]))

    if state["journal"]:
        with st.expander(f"Décisions précédentes ({len(state['journal'])})"):
            for e in state["journal"]:
                st.markdown(f"**Inject {e['inject_id']}** : {e['decision']}")
                afficher_gravite(e["gravite"], f"{e['consequence']}  \n_Délai de décision : {duree(e['delai_s'])}_")

    inject = sc["injects"][i]
    with st.container(border=True):
        st.markdown(f"### Inject {inject['id']} : {inject['heure_simulee']}")
        st.caption(f"Phase : {PHASES.get(inject['phase_nist'], inject['phase_nist'])}  |  "
                   f"Parties prenantes : {', '.join(inject['parties_prenantes'])}")
        st.write(inject["description"])
    st.caption("Le chronomètre de décision a démarré à l'affichage de cet inject.")

    with st.form(f"decision_{i}", clear_on_submit=True):
        decision = st.text_area("Quelle est la décision de l'équipe ?", height=120,
                                placeholder="Décrivez les actions décidées, qui les fait et dans quel ordre.")
        valider = st.form_submit_button("Valider la décision", type="primary")
    if valider:
        if not decision.strip():
            st.warning("Écrivez une décision avant de valider.")
        else:
            try:
                with st.spinner("Simulation des conséquences…"):
                    backend.enregistrer_decision(state, inject, st.session_state["presente"], decision.strip())
                st.session_state["i"] = i + 1
                st.session_state["presente"] = backend.now_iso()
                if st.session_state["i"] >= len(sc["injects"]):
                    st.session_state["phase"] = "fin"
                st.rerun()
            except Exception as e:
                st.error(f"Erreur pendant la simulation : {e}")

# ---------- Phase 3 : résultats ----------
else:
    state = st.session_state["state"]
    if state["postmortem_md"] is None:
        try:
            with st.spinner("Évaluation et rédaction du post-mortem…"):
                backend.terminer(state)
        except Exception as e:
            st.session_state["erreur"] = f"Impossible de terminer l'évaluation : {e}"
            st.error(st.session_state.pop("erreur"))
            st.stop()
    ev = state["evaluation"]
    st.subheader("Résultats de l'exercice")
    c = st.columns(4)
    sg = ev.get("score_global")
    c[0].metric("Score global", f"{sg} / 100" if sg is not None else "n/d")
    c[1].metric("Temps de détection", duree(ev.get("temps_detection_s")))
    c[2].metric("Temps de confinement", duree(ev.get("temps_confinement_s")))
    c[3].metric("Décisions aggravantes", ev.get("nb_decisions_aggravantes", "n/d"))

    st.markdown("**Notes par phase**")
    cols = st.columns(len(PHASES))
    for col, (p, nom) in zip(cols, PHASES.items()):
        v = (ev.get("scores_par_phase") or {}).get(p)
        col.write(nom)
        col.progress((v or 0) / 100, text=f"{v} / 100" if v is not None else "non évaluée")

    onglets = st.tabs(["Rapport post-mortem", "Journal des décisions", "Données (JSON)"])
    with onglets[0]:
        st.markdown(state["postmortem_md"])
    with onglets[1]:
        st.dataframe(state["journal"], use_container_width=True)
    with onglets[2]:
        st.json(state)
    d1, d2 = st.columns(2)
    d1.download_button("Télécharger le rapport (.md)", state["postmortem_md"],
                       file_name="postmortem.md", mime="text/markdown", use_container_width=True)
    d2.download_button("Télécharger l'état (.json)", json.dumps(state, ensure_ascii=False, indent=2),
                       file_name="simulation.json", mime="application/json", use_container_width=True)
