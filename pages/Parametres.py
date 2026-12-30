"""Page Paramètres : personnalisation complète du thème et de l'apparence."""

from html import escape

import streamlit as st
from pymongo.errors import PyMongoError

from config.mongodb import db
from services.actions import moi
from services.dashboard_ui import titre
from services.theme import (
    CLES_COULEURS,
    POLICES,
    PRESETS,
    THEME_DEFAUT_CLAIR,
    THEME_DEFAUT_SOMBRE,
    _contraste_texte,
    normaliser_theme,
)

etat = st.session_state
uid = moi()


def _sync_widgets(cfg: dict):
    """Synchronise les clés des widgets Streamlit avec une configuration de thème."""
    etat["mode_base_picker"] = cfg["mode"]
    etat["slider_radius_theme"] = int(cfg["radius"])
    etat["select_police_theme"] = cfg["police"]
    for cle in CLES_COULEURS:
        etat[f"picker_{cle}"] = cfg[cle]


# Initialisation de l'état de thème à partir de la session / MongoDB
theme_actif = normaliser_theme(
    etat.get("theme_config"),
    sombre_fallback=bool(etat.get("theme_sombre", False)),
)
if "theme_brouillon" not in etat:
    etat.theme_brouillon = dict(theme_actif)
    _sync_widgets(etat.theme_brouillon)
else:
    # S'assurer que toutes les clés de widgets existent
    for cle in CLES_COULEURS:
        etat.setdefault(f"picker_{cle}", etat.theme_brouillon.get(cle, theme_actif[cle]))
    etat.setdefault("mode_base_picker", etat.theme_brouillon.get("mode", theme_actif["mode"]))
    etat.setdefault("slider_radius_theme", int(etat.theme_brouillon.get("radius", theme_actif["radius"])))
    etat.setdefault("select_police_theme", etat.theme_brouillon.get("police", theme_actif["police"]))


def _persister_en_base(propre: dict) -> bool:
    """Enregistre le thème dans MongoDB. Retourne True si la sauvegarde a réussi."""
    est_sombre = propre["mode"] == "sombre"
    try:
        db.utilisateurs.update_one(
            {"_id": uid},
            {"$set": {"theme_config": propre, "sombre": est_sombre}},
        )
        return True
    except PyMongoError:
        return False


def _sauvegarder_theme(config: dict, message: str = "Thème enregistré."):
    propre = normaliser_theme(config, sombre_fallback=config.get("mode") == "sombre")
    est_sombre = propre["mode"] == "sombre"
    etat.theme_config = dict(propre)
    etat.theme_brouillon = dict(propre)
    etat.theme_sombre = est_sombre
    _sync_widgets(propre)
    if _persister_en_base(propre):
        etat.pop("theme_non_enregistre", None)
        st.toast(message)
    else:
        etat.theme_non_enregistre = True
        st.warning("Thème appliqué pour la session, mais impossible de l’enregistrer dans MongoDB.")


def _appliquer_preset(nom: str):
    cfg = normaliser_theme(PRESETS[nom], sombre_fallback=PRESETS[nom]["mode"] == "sombre")
    etat.theme_brouillon = dict(cfg)
    etat.theme_config = dict(cfg)
    etat.theme_sombre = cfg["mode"] == "sombre"
    _sync_widgets(cfg)
    if _persister_en_base(cfg):
        etat.pop("theme_non_enregistre", None)
        st.toast(f"Thème « {nom} » appliqué et enregistré.")
    else:
        etat.theme_non_enregistre = True
        st.toast(f"Thème « {nom} » appliqué pour la session.")


def _maj_mode_base():
    nouveau_mode = etat.get("mode_base_picker", "clair")
    if nouveau_mode == etat.theme_brouillon.get("mode"):
        return
    etat.theme_brouillon["mode"] = nouveau_mode
    etat.theme_brouillon["preset"] = "Personnalisé"
    etat.theme_config = dict(etat.theme_brouillon)
    etat.theme_sombre = nouveau_mode == "sombre"
    etat.theme_non_enregistre = True


def _maj_champ_couleur(cle: str):
    widget_key = f"picker_{cle}"
    if widget_key in etat:
        etat.theme_brouillon[cle] = etat[widget_key]
        etat.theme_brouillon["preset"] = "Personnalisé"
        etat.theme_config = dict(etat.theme_brouillon)
        etat.theme_non_enregistre = True


def _maj_radius():
    etat.theme_brouillon["radius"] = int(etat.get("slider_radius_theme", 10))
    etat.theme_brouillon["preset"] = "Personnalisé"
    etat.theme_config = dict(etat.theme_brouillon)
    etat.theme_non_enregistre = True


def _maj_police():
    etat.theme_brouillon["police"] = etat.get("select_police_theme", "DM Sans")
    etat.theme_brouillon["preset"] = "Personnalisé"
    etat.theme_config = dict(etat.theme_brouillon)
    etat.theme_non_enregistre = True


def _rendre_vignette_preset(nom: str, cfg: dict, actif: bool):
    rg = cfg["rg"]
    btn = cfg["bleu_action"]
    surf = cfg["surface"]
    paper = cfg["paper"]
    ink = cfg["ink"]
    lime = cfg["lime"]
    bordure = rg if actif else cfg["line"]
    epaisseur = "2px" if actif else "1px"
    badge = " · Actif" if actif else ""
    st.html(
        f'<div style="background:{paper};border:{epaisseur} solid {bordure};'
        f'border-radius:10px;padding:10px 12px;margin-bottom:6px;color:{ink};">'
        f'<div style="display:flex;align-items:center;justify-content:space-between;margin-bottom:8px;">'
        f'<strong style="font-size:13px;">{escape(nom)}</strong>'
        f'<small style="opacity:.75;font-size:11px;">{cfg["mode"].capitalize()}{badge}</small>'
        f'</div>'
        f'<div style="display:flex;gap:6px;align-items:center;">'
        f'<span style="width:20px;height:20px;border-radius:50%;background:{rg};display:inline-block;"></span>'
        f'<span style="width:20px;height:20px;border-radius:50%;background:{btn};display:inline-block;"></span>'
        f'<span style="width:20px;height:20px;border-radius:50%;background:{lime};border:1px solid #00000018;display:inline-block;"></span>'
        f'<span style="width:20px;height:20px;border-radius:50%;background:{surf};border:1px solid #00000022;display:inline-block;"></span>'
        f'<span style="width:20px;height:20px;border-radius:50%;background:{ink};display:inline-block;"></span>'
        f'</div></div>'
    )


titre("Paramètres")
st.caption("Personnalisez les couleurs, le mode d’affichage et le style de ResearchGraph. Vos préférences sont enregistrées sur votre compte.")

brouillon = normaliser_theme(etat.theme_brouillon, sombre_fallback=etat.theme_brouillon.get("mode") == "sombre")

# --- Barre d'actions rapide ---
with st.container(horizontal=True, vertical_alignment="center", gap="small", key="actions_parametres"):
    if st.button("Enregistrer le thème", type="primary", icon=":material/save:", on_click=_sauvegarder_theme, args=(brouillon, "Thème enregistré sur votre compte.")):
        pass
    if st.button("Réinitialiser (Clair)", icon=":material/light_mode:", on_click=_sauvegarder_theme, args=(THEME_DEFAUT_CLAIR, "Thème clair par défaut restauré.")):
        pass
    if st.button("Réinitialiser (Sombre)", icon=":material/dark_mode:", on_click=_sauvegarder_theme, args=(THEME_DEFAUT_SOMBRE, "Thème sombre par défaut restauré.")):
        pass

if etat.get("theme_non_enregistre"):
    st.info("Modifications en prévisualisation. Cliquez sur **Enregistrer le thème** pour les sauvegarder.")

onglet_palettes, onglet_couleurs, onglet_style = st.tabs(
    ["Palettes de couleurs", "Couleurs personnalisées", "Forme & typographie"]
)

# --- Onglet 1 : Palettes prédéfinies ---
with onglet_palettes:
    filtre_mode = st.segmented_control(
        "Filtrer par ambiance",
        ["Toutes", "Claires", "Sombres"],
        default="Toutes",
        key="filtre_mode_theme",
    )
    items = [
        (nom, cfg)
        for nom, cfg in PRESETS.items()
        if filtre_mode in (None, "Toutes")
        or (filtre_mode == "Claires" and cfg["mode"] == "clair")
        or (filtre_mode == "Sombres" and cfg["mode"] == "sombre")
    ]
    cols = st.columns(3, gap="medium")
    for idx, (nom, cfg) in enumerate(items):
        with cols[idx % 3]:
            est_actif = brouillon.get("preset") == nom
            _rendre_vignette_preset(nom, cfg, est_actif)
            st.button(
                "Sélectionné" if est_actif else "Appliquer",
                key=f"preset_btn_{nom}",
                type="primary" if est_actif else "secondary",
                width="stretch",
                on_click=_appliquer_preset,
                args=(nom,),
            )

# --- Onglet 2 : Personnalisation fine des couleurs ---
with onglet_couleurs:
    st.radio(
        "Mode de base",
        ["clair", "sombre"],
        format_func=lambda m: "Mode clair" if m == "clair" else "Mode sombre",
        horizontal=True,
        key="mode_base_picker",
        on_change=_maj_mode_base,
    )

    st.subheader("Identité & actions")
    c1, c2, c3, c4 = st.columns(4)
    identite_champs = [
        (c1, "rg", "Marque / Navigation", "Logo, onglet actif, barre de progression"),
        (c2, "bleu_action", "Boutons principaux", "Boutons d’action et filtres sélectionnés"),
        (c3, "accent", "Accent & liens", "Liens, statistiques et badges"),
        (c4, "lime", "Surbrillance / Badge", "Boutons secondaires mis en avant"),
    ]
    for col, cle, label, aide in identite_champs:
        with col:
            st.color_picker(
                label,
                key=f"picker_{cle}",
                help=aide,
                on_change=_maj_champ_couleur,
                args=(cle,),
            )

    st.subheader("Surfaces & fonds")
    s1, s2, s3 = st.columns(3)
    surface_champs = [
        (s1, "surface", "Fond de l’application", "Arrière-plan général des pages"),
        (s2, "paper", "Fond des cartes", "Panneaux, articles et barre du haut"),
        (s3, "tint", "Fond doux / Survol", "Zones mises en valeur et étiquettes"),
    ]
    for col, cle, label, aide in surface_champs:
        with col:
            st.color_picker(
                label,
                key=f"picker_{cle}",
                help=aide,
                on_change=_maj_champ_couleur,
                args=(cle,),
            )

    st.subheader("Textes & bordures")
    t1, t2, t3 = st.columns(3)
    texte_champs = [
        (t1, "ink", "Texte principal", "Titres et paragraphes"),
        (t2, "muted", "Texte secondaire", "Légendes et métadonnées"),
        (t3, "line", "Bordures & lignes", "Contours des cartes et séparateurs"),
    ]
    for col, cle, label, aide in texte_champs:
        with col:
            st.color_picker(
                label,
                key=f"picker_{cle}",
                help=aide,
                on_change=_maj_champ_couleur,
                args=(cle,),
            )

# --- Onglet 3 : Forme & typographie ---
with onglet_style:
    col_r, col_f = st.columns(2)
    with col_r:
        st.slider(
            "Arrondi des cartes (px)",
            min_value=0,
            max_value=24,
            key="slider_radius_theme",
            on_change=_maj_radius,
        )
    with col_f:
        st.selectbox(
            "Police de caractères",
            list(POLICES),
            key="select_police_theme",
            on_change=_maj_police,
        )

# --- Aperçu en direct ---
st.subheader("Aperçu en direct")
t = normaliser_theme(etat.theme_brouillon, sombre_fallback=etat.theme_brouillon.get("mode") == "sombre")
texte_btn = _contraste_texte(t["bleu_action"])
texte_lime = _contraste_texte(t["lime"])
police_css = POLICES.get(t["police"], POLICES["DM Sans"])

st.html(
    f'<div style="background:{t["surface"]};border:1px solid {t["line"]};border-radius:{t["radius"]}px;'
    f'padding:20px;font-family:{police_css};color:{t["ink"]};">'
    f'<div style="display:flex;justify-content:space-between;align-items:center;'
    f'background:{t["paper"]};border:1px solid {t["line"]};border-radius:{t["radius"]}px;'
    f'padding:10px 16px;margin-bottom:14px;">'
    f'<strong style="color:{t["rg"]};font-size:18px;letter-spacing:-0.5px;">ResearchGraph</strong>'
    f'<div style="display:flex;gap:14px;font-size:13px;">'
    f'<span style="color:{t["rg"]};border-bottom:2px solid {t["rg"]};padding-bottom:2px;font-weight:600;">Accueil</span>'
    f'<span style="color:{t["muted"]};">Publications</span>'
    f'<span style="color:{t["muted"]};">Chercheurs</span>'
    f'<span style="color:{t["muted"]};">Paramètres</span>'
    f'</div></div>'
    f'<div style="background:{t["paper"]};border:1px solid {t["line"]};border-radius:{t["radius"]}px;padding:18px;">'
    f'<span style="display:inline-block;background:{t["tint"]};color:{t["accent"]};'
    f'font-size:11px;font-weight:700;padding:3px 9px;border-radius:99px;margin-bottom:8px;">'
    f'THÈME : {escape(t["preset"])} · {t["mode"].upper()}</span>'
    f'<h3 style="margin:0 0 6px;color:{t["ink"]};">Exploration des réseaux de collaboration</h3>'
    f'<p style="margin:0 0 14px;color:{t["muted"]};font-size:14px;line-height:1.5;">'
    f'Exemple de carte de publication avec votre palette active, les bordures et la typographie sélectionnées.</p>'
    f'<div style="display:flex;gap:10px;align-items:center;flex-wrap:wrap;">'
    f'<span style="background:{t["bleu_action"]};color:{texte_btn};padding:8px 16px;border-radius:99px;'
    f'font-size:13px;font-weight:600;">Bouton principal</span>'
    f'<span style="background:{t["lime"]};color:{texte_lime};padding:8px 16px;border-radius:99px;'
    f'font-size:13px;font-weight:600;">Badge accent</span>'
    f'<span style="color:{t["accent"]};font-size:13px;font-weight:600;text-decoration:underline;">Lien d’article</span>'
    f'</div></div></div>'
)

st.caption("Les palettes prédéfinies s’appliquent et s’enregistrent immédiatement. Pour vos couleurs personnalisées, cliquez sur « Enregistrer le thème ».")
