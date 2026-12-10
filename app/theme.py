"""Thème visuel : CSS et petits composants HTML. Tout texte venant des données est échappé."""
import html

PHASE_COULEURS = {"detection": "#3b82f6", "confinement": "#f59e0b", "eradication": "#ef4444",
                  "recuperation": "#10b981", "communication": "#a855f7"}
PHASE_NOMS = {"detection": "Détection", "confinement": "Confinement", "eradication": "Éradication",
              "recuperation": "Récupération", "communication": "Communication"}
GRAVITE_COULEURS = {"contenue": "#10b981", "stable": "#64748b", "aggravee": "#ef4444"}
GRAVITE_NOMS = {"contenue": "Maîtrisé", "stable": "Stable", "aggravee": "Aggravé"}
DIFF_COULEURS = {"facile": "#10b981", "moyenne": "#f59e0b", "difficile": "#ef4444"}

CSS = """
<style>
#MainMenu, footer {visibility: hidden;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {padding-top: 1.5rem; max-width: 1200px;}
.hero {background: linear-gradient(120deg, #0e7490 0%, #4f46e5 55%, #7c3aed 100%);
  border-radius: 18px; padding: 26px 32px; margin-bottom: 18px; box-shadow: 0 10px 30px rgba(79,70,229,.25);}
.hero h1 {margin: 0; font-size: 1.9rem; color: #fff; letter-spacing: .2px;}
.hero p {margin: 6px 0 0; color: #dbeafe; font-size: .98rem;}
.badge {display: inline-block; padding: 2px 10px; margin: 2px 6px 2px 0; border-radius: 999px;
  font-size: .75rem; font-weight: 600; letter-spacing: .3px;}
.card {background: #111a2e; border: 1px solid #1e2a44; border-left: 5px solid var(--c, #22d3ee);
  border-radius: 14px; padding: 16px 20px; margin: 8px 0;}
.card h3, .card h4 {margin: 0 0 6px; color: #f1f5f9;}
.card p {margin: 4px 0; color: #cbd5e1; line-height: 1.5;}
.inject {background: linear-gradient(135deg, #111a2e 0%, #162038 100%); border: 1px solid #25355a;
  border-left: 6px solid var(--c, #22d3ee); border-radius: 16px; padding: 20px 24px; margin: 10px 0;
  box-shadow: 0 6px 22px rgba(0,0,0,.25);}
.inject .heure {font-family: ui-monospace, monospace; color: #94a3b8; font-size: .85rem;}
.inject .texte {font-size: 1.12rem; color: #f8fafc; line-height: 1.6; margin-top: 10px;}
.stepper {display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin: 6px 0 14px;}
.step {width: 34px; height: 34px; border-radius: 50%; display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: .85rem; border: 2px solid #334155; color: #64748b; background: #0f172a;}
.step.done {color: #fff; border-color: transparent;}
.step.now {color: #fff; border-color: #22d3ee; box-shadow: 0 0 0 4px rgba(34,211,238,.2); background: #0e7490;}
.bar {height: 10px; border-radius: 999px; background: #1e293b; overflow: hidden;}
.bar > div {height: 100%; border-radius: 999px;}
.chrono {display: inline-block; font-family: ui-monospace, monospace; font-size: 1.6rem; font-weight: 700;
  padding: 6px 18px; border-radius: 12px;}
.chrono.ok {background: #052e22; color: #34d399;} .chrono.warn {background: #3b2a05; color: #fbbf24;}
.chrono.bad {background: #3b0a0a; color: #f87171;}
.score {font-size: 3.4rem; font-weight: 800; line-height: 1;}
.kpi {background: #111a2e; border: 1px solid #1e2a44; border-radius: 14px; padding: 14px 18px;}
.kpi .l {color: #94a3b8; font-size: .8rem; text-transform: uppercase; letter-spacing: .6px;}
.kpi .v {color: #f1f5f9; font-size: 1.6rem; font-weight: 700; margin-top: 4px;}
.tl {border-left: 3px solid #25355a; margin-left: 10px; padding-left: 22px;}
.tl .ev {position: relative; margin-bottom: 18px;}
.tl .ev::before {content: ""; position: absolute; left: -31px; top: 6px; width: 14px; height: 14px;
  border-radius: 50%; background: var(--c, #22d3ee); border: 3px solid #0b1220;}
div.stButton > button[kind="primary"], div.stFormSubmitButton > button[kind="primaryFormSubmit"] {
  background: linear-gradient(120deg, #06b6d4, #6366f1); border: none; color: #fff; font-weight: 700;
  border-radius: 12px; padding: .55rem 1.2rem; transition: transform .1s, box-shadow .2s;}
div.stButton > button[kind="primary"]:hover, div.stFormSubmitButton > button[kind="primaryFormSubmit"]:hover {
  transform: translateY(-1px); box-shadow: 0 8px 20px rgba(99,102,241,.4);}
div.stButton > button[kind="secondary"] {border-radius: 12px;}
section[data-testid="stSidebar"] {background: #0a1020; border-right: 1px solid #1e2a44;}
</style>
"""


def esc(x) -> str:
    return html.escape(str(x))


def injecter(st):
    st.markdown(CSS, unsafe_allow_html=True)


def badge(texte, couleur) -> str:
    return (f'<span class="badge" style="background:{couleur}22;color:{couleur};'
            f'border:1px solid {couleur}66">{esc(texte)}</span>')


def hero(titre, sous_titre) -> str:
    return f'<div class="hero"><h1>{esc(titre)}</h1><p>{esc(sous_titre)}</p></div>'


def stepper(injects, journal, courant) -> str:
    gravites = {e["inject_id"]: e["gravite"] for e in journal}
    pas = []
    for idx, i in enumerate(injects):
        if i["id"] in gravites:
            c = GRAVITE_COULEURS[gravites[i["id"]]]
            pas.append(f'<div class="step done" style="background:{c}" title="Inject {i["id"]}">{i["id"]}</div>')
        elif idx == courant:
            pas.append(f'<div class="step now" title="En cours">{i["id"]}</div>')
        else:
            pas.append(f'<div class="step" title="À venir">{i["id"]}</div>')
    return '<div class="stepper">' + "".join(pas) + "</div>"


def niveau_crise(journal) -> int:
    v = 50
    for e in journal:
        v += {"contenue": -10, "stable": 0, "aggravee": 20}.get(e["gravite"], 0)
    return max(0, min(100, v))


def barre_crise(v) -> str:
    c = "#10b981" if v < 40 else "#f59e0b" if v < 70 else "#ef4444"
    return (f'<div class="bar"><div style="width:{v}%;background:{c}"></div></div>'
            f'<div style="color:#94a3b8;font-size:.8rem;margin-top:4px">{v} / 100</div>')


def kpi(label, valeur) -> str:
    return f'<div class="kpi"><div class="l">{esc(label)}</div><div class="v">{esc(valeur)}</div></div>'


def couleur_score(s):
    return "#94a3b8" if s is None else "#10b981" if s >= 75 else "#f59e0b" if s >= 50 else "#ef4444"
