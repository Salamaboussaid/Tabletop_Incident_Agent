import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import streamlit as st

from app import backend, theme
from app.theme import PHASE_COULEURS, PHASE_NOMS, GRAVITE_COULEURS, GRAVITE_NOMS, DIFF_COULEURS, esc

try:
    import plotly.graph_objects as go
except ImportError:  # l'application fonctionne sans plotly, avec des graphiques simples
    go = None

def rerun():
    (getattr(st, "rerun", None) or st.experimental_rerun)()


st.set_page_config(page_title="Simulation tabletop", page_icon="🛡️", layout="wide")
theme.injecter(st)

TYPES = {"ransomware": "Ransomware", "phishing": "Phishing / compromission de compte",
         "fuite_donnees": "Fuite de données"}
ROLES = ["RSSI", "Analyste SOC", "Direction", "Responsable communication", "Équipe complète"]
ACTIONS = {
    "detection": ["Alerter le RSSI", "Qualifier l'incident", "Ouvrir un ticket d'incident",
                  "Consulter les journaux", "Activer la cellule de crise"],
    "confinement": ["Isoler les machines du réseau", "Désactiver les comptes compromis", "Bloquer les flux suspects",
                    "Couper l'accès aux serveurs touchés", "Passer en mode dégradé"],
    "eradication": ["Changer les mots de passe privilégiés", "Supprimer l'accès de l'attaquant",
                    "Conserver les journaux et les preuves", "Analyser les postes touchés", "Appliquer les correctifs"],
    "recuperation": ["Restaurer depuis des sauvegardes saines", "Vérifier l'intégrité avant remise en service",
                     "Reprise progressive par priorité", "Surveiller après la reprise", "Communiquer un calendrier"],
    "communication": ["Informer la direction", "Préparer un communiqué", "Notifier l'autorité compétente",
                      "Prévenir les clients ou usagers", "Désigner un porte-parole"],
}
CLES = ["phase", "state", "i", "presente", "erreur", "exercice_id", "fichier", "aide"]


def reinitialiser():
    for k in CLES:
        st.session_state.pop(k, None)


def duree(s):
    if s is None:
        return "non atteint"
    m, sec = divmod(int(round(s)), 60)
    return f"{m} min {sec:02d} s" if m else f"{sec} s"


def demarrer(scenario, exercice_id):
    st.session_state.update(
        state={"scenario": scenario, "journal": [], "evaluation": None, "postmortem_md": None,
               "meta": {"equipe": st.session_state.get("equipe", "Équipe 1"),
                        "role": st.session_state.get("role", ROLES[-1]), "exercice_id": exercice_id,
                        "date": backend.now_iso()}},
        i=0, presente=backend.now_iso(), phase="jeu", exercice_id=exercice_id)
    rerun()


def _chronometre(presente_iso):
    s = max(0, (datetime.now() - datetime.fromisoformat(presente_iso)).total_seconds())
    cls = "ok" if s < 120 else "warn" if s < 300 else "bad"
    m, sec = divmod(int(s), 60)
    st.markdown(f'<div class="chrono {cls}">⏱ {m:02d}:{sec:02d}</div>', unsafe_allow_html=True)


# st.fragment (qui rafraîchit le chronomètre chaque seconde) existe depuis Streamlit 1.37.
# Sur une version plus ancienne, le chronomètre s'affiche sans se rafraîchir tout seul.
chronometre = st.fragment(run_every=1)(_chronometre) if hasattr(st, "fragment") else _chronometre


# ====================================================================== barre latérale
with st.sidebar:
    st.markdown("## 🛡️ Tabletop")
    st.caption("Exercice fictif et défensif : aucune attaque réelle n'est exécutée.")
    st.session_state.setdefault("equipe", "Équipe 1")
    st.text_input("Nom de l'équipe", key="equipe")
    st.selectbox("Rôle joué", ROLES, index=len(ROLES) - 1, key="role")
    if st.session_state.get("state"):
        etat = st.session_state["state"]
        sc = etat["scenario"]
        st.markdown("**Niveau de crise**")
        st.markdown(theme.barre_crise(theme.niveau_crise(etat["journal"])), unsafe_allow_html=True)
        st.markdown("")
        st.markdown(f"**{esc(sc['titre'])}**")
    st.markdown("---")
    st.caption("Agents")
    st.markdown("".join(theme.badge(f"{k} : {v}", "#22d3ee" if v in ("réel", "actif") else "#94a3b8")
                        for k, v in backend.modes().items()), unsafe_allow_html=True)
    if st.button("Nouvelle simulation", key="reset", use_container_width=True):
        reinitialiser()
        rerun()

st.session_state.setdefault("phase", "config")
st.markdown(theme.hero("Simulation d'exercice de réponse à incident",
                       "Entraînez votre équipe sur des crises fictives, décision par décision."),
            unsafe_allow_html=True)
if st.session_state.get("erreur"):
    st.error(st.session_state.pop("erreur"))

onglet_ex, onglet_hist = st.tabs(["Exercice", "Historique"])

# ====================================================================== onglet Exercice
with onglet_ex:
    # ------------------------------------------------------------------ 1. choix de l'exercice
    if st.session_state["phase"] == "config":
        st.subheader("Choisissez un exercice")
        lib = backend.bibliotheque()
        c1, c2, c3 = st.columns(3)
        f_type = c1.selectbox("Type", ["Tous"] + list(TYPES), format_func=lambda x: x if x == "Tous" else TYPES[x])
        f_diff = c2.selectbox("Difficulté", ["Toutes", "facile", "moyenne", "difficile"])
        secteurs = sorted({e["scenario"]["secteur"] for e in lib})
        f_sect = c3.selectbox("Secteur", ["Tous"] + secteurs)
        visibles = [e for e in lib
                    if f_type in ("Tous", e["scenario"]["type_incident"])
                    and f_diff in ("Toutes", e["scenario"]["difficulte"])
                    and f_sect in ("Tous", e["scenario"]["secteur"])]
        if not visibles:
            st.info("Aucun exercice ne correspond à ces filtres.")
        cols = st.columns(2)
        for n, e in enumerate(visibles):
            sc = e["scenario"]
            with cols[n % 2]:
                phases = sorted({i["phase_nist"] for i in sc["injects"]})
                st.markdown(
                    f'<div class="card" style="--c:{DIFF_COULEURS[sc["difficulte"]]}">'
                    f'<h3>{esc(sc["titre"])}</h3>'
                    f'{theme.badge(TYPES.get(sc["type_incident"], sc["type_incident"]), "#22d3ee")}'
                    f'{theme.badge(sc["secteur"], "#a855f7")}'
                    f'{theme.badge(sc["difficulte"], DIFF_COULEURS[sc["difficulte"]])}'
                    f'{theme.badge(str(len(sc["injects"])) + " injects", "#94a3b8")}'
                    f'<p>{esc(sc["contexte"][:210])}…</p></div>', unsafe_allow_html=True)
                if st.button("Jouer cet exercice", key=f"jouer_{e['id']}", type="primary",
                             use_container_width=True):
                    demarrer(json.loads(json.dumps(sc)), e["id"])

        with st.expander("Ou générer un scénario avec l'IA"):
            with st.form("gen"):
                g1, g2 = st.columns(2)
                type_incident = g1.selectbox("Type d'incident", list(TYPES), format_func=TYPES.get, key="g_type")
                difficulte = g2.selectbox("Difficulté", ["facile", "moyenne", "difficile"], index=1, key="g_diff")
                secteur = g1.text_input("Secteur", "santé", key="g_sect")
                taille = g2.text_input("Taille de l'organisation", "Environ 200 employés", key="g_taille")
                lancer = st.form_submit_button("Générer le scénario", type="primary")
            if lancer:
                try:
                    with st.spinner("Génération du scénario…"):
                        scenario = backend.generer_scenario(type_incident, secteur, taille, difficulte)
                    demarrer(scenario, "genere")
                except Exception as e:
                    st.session_state["erreur"] = f"Impossible de générer le scénario : {e}"
                    rerun()

    # ------------------------------------------------------------------ 2. déroulement
    elif st.session_state["phase"] == "jeu":
        state, i = st.session_state["state"], st.session_state["i"]
        sc = state["scenario"]
        inject = sc["injects"][i]
        couleur = PHASE_COULEURS.get(inject["phase_nist"], "#22d3ee")

        st.markdown(f"### {esc(sc['titre'])}")
        st.markdown(theme.stepper(sc["injects"], state["journal"], i), unsafe_allow_html=True)
        with st.expander("Contexte de l'exercice", expanded=(i == 0)):
            st.write(sc["contexte"])
            st.write("**Actifs concernés :** " + ", ".join(sc["actifs_touches"]))
            st.caption("Indicateurs fictifs : " + " ; ".join(sc["ioc_fictifs"]))

        gauche, droite = st.columns([3, 1])
        with gauche:
            st.markdown(
                f'<div class="inject" style="--c:{couleur}"><span class="heure">{esc(inject["heure_simulee"])}</span> '
                f'{theme.badge("Inject " + str(inject["id"]) + " / " + str(len(sc["injects"])), "#22d3ee")}'
                f'{theme.badge(PHASE_NOMS.get(inject["phase_nist"], inject["phase_nist"]), couleur)}'
                f'<div class="texte">{esc(inject["description"])}</div>'
                f'<div style="margin-top:12px">'
                + "".join(theme.badge(p, "#64748b") for p in inject["parties_prenantes"]) +
                '</div></div>', unsafe_allow_html=True)
        with droite:
            st.caption("Temps de réflexion")
            chronometre(st.session_state["presente"])

        with st.form(f"decision_{i}", clear_on_submit=True):
            options_actions = ACTIONS.get(inject["phase_nist"], [])
            if hasattr(st, "pills"):
                choix = st.pills("Actions rapides (facultatif)", options_actions,
                                 selection_mode="multi", key=f"pills_{i}")
            else:
                choix = st.multiselect("Actions rapides (facultatif)", options_actions, key=f"pills_{i}")
            decision = st.text_area("Décision de l'équipe", key=f"dec_{i}", height=110,
                                    placeholder="Qui fait quoi, dans quel ordre, avec quels moyens ?")
            valider = st.form_submit_button("Valider la décision", type="primary")
        if valider:
            texte = ". ".join(list(choix or []) + ([decision.strip()] if decision.strip() else []))
            if not texte:
                st.warning("Écrivez une décision ou choisissez au moins une action avant de valider.")
            else:
                try:
                    with st.spinner("Simulation des conséquences…"):
                        e = backend.enregistrer_decision(state, inject, st.session_state["presente"], texte)
                    st.session_state["i"] = i + 1
                    st.session_state["presente"] = backend.now_iso()
                    if st.session_state["i"] >= len(sc["injects"]):
                        st.session_state["phase"] = "fin"
                    rerun()
                except Exception as err:
                    st.error(f"Erreur pendant la simulation : {err}")

        if state["journal"]:
            dernier = state["journal"][-1]
            c = GRAVITE_COULEURS[dernier["gravite"]]
            st.markdown(
                f'<div class="card" style="--c:{c}"><h4>Conséquence de la dernière décision '
                f'{theme.badge(GRAVITE_NOMS[dernier["gravite"]], c)}</h4>'
                f'<p>{esc(dernier["consequence"])}</p>'
                f'<p style="color:#94a3b8;font-size:.85rem">Délai de décision : {duree(dernier["delai_s"])}</p></div>',
                unsafe_allow_html=True)
            if len(state["journal"]) > 1:
                with st.expander("Toutes les décisions précédentes"):
                    for e in state["journal"][:-1]:
                        c = GRAVITE_COULEURS[e["gravite"]]
                        st.markdown(
                            f'<div class="card" style="--c:{c}"><p><b>Inject {e["inject_id"]}</b> '
                            f'{theme.badge(GRAVITE_NOMS[e["gravite"]], c)}</p><p>{esc(e["decision"])}</p>'
                            f'<p style="color:#94a3b8">{esc(e["consequence"])}</p></div>', unsafe_allow_html=True)

    # ------------------------------------------------------------------ 3. résultats
    else:
        state = st.session_state["state"]
        if state["postmortem_md"] is None:
            try:
                with st.spinner("Évaluation et rédaction du post-mortem…"):
                    backend.terminer(state)
                    st.session_state["fichier"] = backend.sauvegarder(state)
            except Exception as err:
                st.session_state["erreur"] = f"Impossible de terminer l'évaluation : {err}"
                st.error(st.session_state.pop("erreur"))
                st.stop()
        ev, sc = state["evaluation"], state["scenario"]
        sg = ev.get("score_global")

        a, b = st.columns([1, 3])
        with a:
            st.markdown(f'<div class="kpi"><div class="l">Score global</div>'
                        f'<div class="score" style="color:{theme.couleur_score(sg)}">'
                        f'{sg if sg is not None else "n/d"}<span style="font-size:1.2rem;color:#94a3b8"> / 100</span>'
                        f'</div></div>', unsafe_allow_html=True)
        with b:
            k = st.columns(3)
            k[0].markdown(theme.kpi("Temps de détection", duree(ev.get("temps_detection_s"))), unsafe_allow_html=True)
            k[1].markdown(theme.kpi("Temps de confinement", duree(ev.get("temps_confinement_s"))), unsafe_allow_html=True)
            k[2].markdown(theme.kpi("Décisions aggravantes", ev.get("nb_decisions_aggravantes", "n/d")),
                          unsafe_allow_html=True)
        if sg is None:
            st.info("Les notes par phase ne sont pas disponibles : l'évaluation qualitative nécessite Gemini "
                    "(clé GEMINI_API_KEY). Les temps et le rapport restent disponibles.")

        g1, g2 = st.columns(2)
        scores = ev.get("scores_par_phase") or {}
        with g1:
            st.markdown("**Profil par phase**")
            if go:
                noms = [PHASE_NOMS[p] for p in PHASE_NOMS]
                vals = [scores.get(p) or 0 for p in PHASE_NOMS]
                fig = go.Figure(go.Scatterpolar(r=vals + vals[:1], theta=noms + noms[:1], fill="toself",
                                                line_color="#22d3ee", fillcolor="rgba(34,211,238,.25)"))
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", height=330,
                                  margin=dict(l=40, r=40, t=20, b=20),
                                  polar=dict(bgcolor="rgba(0,0,0,0)", radialaxis=dict(range=[0, 100])))
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart({PHASE_NOMS[p]: (scores.get(p) or 0) for p in PHASE_NOMS})
        with g2:
            st.markdown("**Temps de décision par inject**")
            if go:
                fig = go.Figure(go.Bar(
                    x=[f"Inject {e['inject_id']}" for e in state["journal"]],
                    y=[e["delai_s"] for e in state["journal"]],
                    marker_color=[GRAVITE_COULEURS[e["gravite"]] for e in state["journal"]],
                    text=[GRAVITE_NOMS[e["gravite"]] for e in state["journal"]]))
                fig.update_layout(template="plotly_dark", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                                  height=330, margin=dict(l=10, r=10, t=20, b=20), yaxis_title="secondes")
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.bar_chart({f"Inject {e['inject_id']}": e["delai_s"] for e in state["journal"]})

        t1, t2, t3, t4 = st.tabs(["Rapport post-mortem", "Chronologie", "Journal (tableau)", "Données JSON"])
        with t1:
            st.markdown(state["postmortem_md"])
        with t2:
            injects = {i["id"]: i for i in sc["injects"]}
            html_tl = '<div class="tl">'
            for e in state["journal"]:
                i_ = injects.get(e["inject_id"], {})
                c = GRAVITE_COULEURS[e["gravite"]]
                html_tl += (f'<div class="ev" style="--c:{c}"><span class="heure" style="color:#94a3b8">'
                            f'{esc(i_.get("heure_simulee", ""))}</span> '
                            f'{theme.badge(PHASE_NOMS.get(i_.get("phase_nist"), "?"), PHASE_COULEURS.get(i_.get("phase_nist"), "#64748b"))}'
                            f'{theme.badge(GRAVITE_NOMS[e["gravite"]], c)}'
                            f'<p style="margin:6px 0 2px;color:#e2e8f0"><b>{esc(i_.get("description", ""))}</b></p>'
                            f'<p style="margin:2px 0;color:#cbd5e1">Décision : {esc(e["decision"])}</p>'
                            f'<p style="margin:2px 0;color:#94a3b8">{esc(e["consequence"])} '
                            f'({duree(e["delai_s"])})</p></div>')
            st.markdown(html_tl + "</div>", unsafe_allow_html=True)
        with t3:
            st.dataframe(state["journal"], use_container_width=True)
        with t4:
            st.json(state)

        d1, d2, d3, d4 = st.columns(4)
        d1.download_button("Rapport (.md)", state["postmortem_md"], file_name="postmortem.md",
                           mime="text/markdown", use_container_width=True)
        d2.download_button("État (.json)", json.dumps(state, ensure_ascii=False, indent=2),
                           file_name="simulation.json", mime="application/json", use_container_width=True)
        if d3.button("Rejouer le même exercice", use_container_width=True, key="rejouer"):
            ex_id = st.session_state.get("exercice_id")
            scenario = json.loads(json.dumps(sc))
            reinitialiser()
            st.session_state["exercice_id"] = ex_id
            demarrer(scenario, ex_id)
        if d4.button("Nouvel exercice", use_container_width=True, key="nouveau", type="primary"):
            reinitialiser()
            rerun()

# ====================================================================== onglet Historique
with onglet_hist:
    runs = backend.historique()
    if not runs:
        st.info("Aucune simulation terminée pour l'instant. Vos résultats apparaîtront ici.")
    else:
        st.subheader("Vos simulations")
        st.dataframe(runs, use_container_width=True, hide_index=True)
        notes = [(r["date"][:16].replace("T", " "), r["score"]) for r in reversed(runs) if r["score"] is not None]
        if len(notes) > 1:
            st.markdown("**Évolution du score**")
            st.line_chart({"score": [n[1] for n in notes]}, height=220)
        choix = st.selectbox("Ouvrir un rapport", [r["fichier"] for r in runs], key="hist_choix")
        if choix:
            ancien = backend.charger(choix)
            st.markdown(ancien.get("postmortem_md") or "_Pas de rapport pour cette simulation._")
