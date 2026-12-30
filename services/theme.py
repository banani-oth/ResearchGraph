"""Gestion des thèmes personnalisables de ResearchGraph."""

from __future__ import annotations

import re

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")

POLICES: dict[str, str] = {
    "DM Sans": 'DM,"Segoe UI",Arial,sans-serif',
    "Système": '"Segoe UI",system-ui,-apple-system,Roboto,Arial,sans-serif',
    "Serif": 'Georgia,"Times New Roman",serif',
    "Monospace": '"Cascadia Code","Consolas","Courier New",monospace',
}

CLES_COULEURS = (
    "rg",
    "bleu_action",
    "accent",
    "lime",
    "surface",
    "paper",
    "tint",
    "ink",
    "muted",
    "line",
)

THEME_DEFAUT_CLAIR: dict = {
    "preset": "Océan (défaut)",
    "mode": "clair",
    "rg": "#00867f",
    "bleu_action": "#006eab",
    "accent": "#0073ad",
    "lime": "#b6f2d6",
    "surface": "#f1f3f5",
    "paper": "#ffffff",
    "tint": "#e7f4fb",
    "ink": "#192c34",
    "muted": "#54646d",
    "line": "#dfe5e8",
    "radius": 10,
    "police": "DM Sans",
}

THEME_DEFAUT_SOMBRE: dict = {
    "preset": "Sombre Teal",
    "mode": "sombre",
    "rg": "#78dbc7",
    "bleu_action": "#066da9",
    "accent": "#b6f2d6",
    "lime": "#dfff44",
    "surface": "#141e20",
    "paper": "#222b2f",
    "tint": "#28443e",
    "ink": "#f2f6f5",
    "muted": "#bac5c8",
    "line": "#3b4548",
    "radius": 10,
    "police": "DM Sans",
}

PRESETS: dict[str, dict] = {
    # --- Thèmes clairs ---
    "Océan (défaut)": {**THEME_DEFAUT_CLAIR},
    "Émeraude": {
        "preset": "Émeraude",
        "mode": "clair",
        "rg": "#059669",
        "bleu_action": "#047857",
        "accent": "#065f46",
        "lime": "#a7f3d0",
        "surface": "#ecfdf5",
        "paper": "#ffffff",
        "tint": "#d1fae5",
        "ink": "#064e3b",
        "muted": "#3f6256",
        "line": "#a7f3d0",
        "radius": 12,
        "police": "DM Sans",
    },
    "Indigo": {
        "preset": "Indigo",
        "mode": "clair",
        "rg": "#4f46e5",
        "bleu_action": "#4338ca",
        "accent": "#3730a3",
        "lime": "#c7d2fe",
        "surface": "#eef2ff",
        "paper": "#ffffff",
        "tint": "#e0e7ff",
        "ink": "#1e1b4b",
        "muted": "#4b4b75",
        "line": "#c7d2fe",
        "radius": 12,
        "police": "DM Sans",
    },
    "Violet Royal": {
        "preset": "Violet Royal",
        "mode": "clair",
        "rg": "#7c3aed",
        "bleu_action": "#6d28d9",
        "accent": "#5b21b6",
        "lime": "#ddd6fe",
        "surface": "#f5f3ff",
        "paper": "#ffffff",
        "tint": "#ede9fe",
        "ink": "#2e1065",
        "muted": "#5b487d",
        "line": "#ddd6fe",
        "radius": 14,
        "police": "DM Sans",
    },
    "Rose Corail": {
        "preset": "Rose Corail",
        "mode": "clair",
        "rg": "#e11d48",
        "bleu_action": "#be123c",
        "accent": "#9f1239",
        "lime": "#fecdd3",
        "surface": "#fff1f2",
        "paper": "#ffffff",
        "tint": "#ffe4e6",
        "ink": "#4c0519",
        "muted": "#754454",
        "line": "#fecdd3",
        "radius": 14,
        "police": "DM Sans",
    },
    "Ambre & Or": {
        "preset": "Ambre & Or",
        "mode": "clair",
        "rg": "#d97706",
        "bleu_action": "#b45309",
        "accent": "#92400e",
        "lime": "#fde68a",
        "surface": "#fffbeb",
        "paper": "#ffffff",
        "tint": "#fef3c7",
        "ink": "#451a03",
        "muted": "#755228",
        "line": "#fde68a",
        "radius": 10,
        "police": "DM Sans",
    },
    "Sable & Terracotta": {
        "preset": "Sable & Terracotta",
        "mode": "clair",
        "rg": "#c2410c",
        "bleu_action": "#9a3412",
        "accent": "#7c2d12",
        "lime": "#fed7aa",
        "surface": "#fff7ed",
        "paper": "#ffffff",
        "tint": "#ffedd5",
        "ink": "#431407",
        "muted": "#754d3d",
        "line": "#fed7aa",
        "radius": 10,
        "police": "Serif",
    },
    "Ardoise Pro": {
        "preset": "Ardoise Pro",
        "mode": "clair",
        "rg": "#0f172a",
        "bleu_action": "#1d4ed8",
        "accent": "#2563eb",
        "lime": "#bfdbfe",
        "surface": "#f1f5f9",
        "paper": "#ffffff",
        "tint": "#dbeafe",
        "ink": "#0f172a",
        "muted": "#475569",
        "line": "#cbd5e1",
        "radius": 8,
        "police": "Système",
    },
    # --- Thèmes sombres ---
    "Sombre Teal": {**THEME_DEFAUT_SOMBRE},
    "Sombre Minuit": {
        "preset": "Sombre Minuit",
        "mode": "sombre",
        "rg": "#38bdf8",
        "bleu_action": "#0284c7",
        "accent": "#7dd3fc",
        "lime": "#38bdf8",
        "surface": "#0b1120",
        "paper": "#151f32",
        "tint": "#1e3a5f",
        "ink": "#f1f5f9",
        "muted": "#94a3b8",
        "line": "#283548",
        "radius": 10,
        "police": "DM Sans",
    },
    "Sombre Violet": {
        "preset": "Sombre Violet",
        "mode": "sombre",
        "rg": "#a78bfa",
        "bleu_action": "#7c3aed",
        "accent": "#c4b5fd",
        "lime": "#a78bfa",
        "surface": "#131022",
        "paper": "#1e1933",
        "tint": "#2e2454",
        "ink": "#f5f3ff",
        "muted": "#b8b0d4",
        "line": "#352c52",
        "radius": 12,
        "police": "DM Sans",
    },
    "Sombre Émeraude": {
        "preset": "Sombre Émeraude",
        "mode": "sombre",
        "rg": "#34d399",
        "bleu_action": "#059669",
        "accent": "#6ee7b7",
        "lime": "#34d399",
        "surface": "#0d1b16",
        "paper": "#162a23",
        "tint": "#1f4235",
        "ink": "#ecfdf5",
        "muted": "#9dc4b3",
        "line": "#264538",
        "radius": 12,
        "police": "DM Sans",
    },
    "Sombre Néon Cyber": {
        "preset": "Sombre Néon Cyber",
        "mode": "sombre",
        "rg": "#f472b6",
        "bleu_action": "#db2777",
        "accent": "#f9a8d4",
        "lime": "#22d3ee",
        "surface": "#0f0e17",
        "paper": "#1a1829",
        "tint": "#321f3d",
        "ink": "#f8f5ff",
        "muted": "#b7aec9",
        "line": "#352f4d",
        "radius": 12,
        "police": "DM Sans",
    },
    "Sombre Ambre": {
        "preset": "Sombre Ambre",
        "mode": "sombre",
        "rg": "#fbbf24",
        "bleu_action": "#d97706",
        "accent": "#fcd34d",
        "lime": "#fbbf24",
        "surface": "#17130e",
        "paper": "#241e16",
        "tint": "#3d2f18",
        "ink": "#fefce8",
        "muted": "#c7bca4",
        "line": "#3f3526",
        "radius": 10,
        "police": "DM Sans",
    },
}


def valider_couleur(valeur: object, secours: str) -> str:
    """Retourne un code hexadécimal #RRGGBB sûr ou la valeur de secours."""
    if isinstance(valeur, str):
        propre = valeur.strip()
        if _HEX_RE.fullmatch(propre):
            return propre.lower()
    return secours.lower()


def _luminance(hex_color: str) -> float:
    """Luminance relative approximative (0 = noir, 1 = blanc)."""
    h = hex_color.lstrip("#")
    r, g, b = int(h[0:2], 16) / 255.0, int(h[2:4], 16) / 255.0, int(h[4:6], 16) / 255.0
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def _contraste_texte(hex_bg: str) -> str:
    """Retourne noir ou blanc selon le meilleur contraste sur un fond."""
    return "#11181c" if _luminance(hex_bg) > 0.56 else "#ffffff"


def _ajuster(hex_color: str, facteur: float) -> str:
    h = hex_color.lstrip("#")
    r = max(0, min(255, int(int(h[0:2], 16) * facteur)))
    g = max(0, min(255, int(int(h[2:4], 16) * facteur)))
    b = max(0, min(255, int(int(h[4:6], 16) * facteur)))
    return f"#{r:02x}{g:02x}{b:02x}"


def normaliser_theme(brut: dict | None, sombre_fallback: bool = False) -> dict:
    """Fusionne une configuration stockée avec les valeurs par défaut sûres."""
    base = THEME_DEFAUT_SOMBRE if sombre_fallback else THEME_DEFAUT_CLAIR
    if not isinstance(brut, dict):
        return dict(base)

    mode = brut.get("mode")
    if mode not in ("clair", "sombre"):
        mode = base["mode"]
    ref = THEME_DEFAUT_SOMBRE if mode == "sombre" else THEME_DEFAUT_CLAIR

    preset = brut.get("preset")
    if not isinstance(preset, str) or not preset.strip():
        preset = "Personnalisé"

    radius = brut.get("radius", ref["radius"])
    try:
        radius = max(0, min(28, int(radius)))
    except (TypeError, ValueError):
        radius = ref["radius"]

    police = brut.get("police", ref["police"])
    if police not in POLICES:
        police = ref["police"]

    resultat = {
        "preset": preset[:40],
        "mode": mode,
        "radius": radius,
        "police": police,
    }
    for cle in CLES_COULEURS:
        resultat[cle] = valider_couleur(brut.get(cle), ref[cle])
    return resultat


def generer_css_theme(config: dict | None, sombre_fallback: bool = False) -> str:
    """Génère le bloc `<style>` qui applique la palette personnalisée à toute l'application."""
    t = normaliser_theme(config, sombre_fallback=sombre_fallback)
    police_css = POLICES.get(t["police"], POLICES["DM Sans"])
    texte_btn = _contraste_texte(t["bleu_action"])
    texte_lime = _contraste_texte(t["lime"])
    hover_btn = _ajuster(t["bleu_action"], 0.84)
    input_bg = _ajuster(t["paper"], 1.18) if t["mode"] == "sombre" else t["paper"]
    btn_sec_bg = _ajuster(t["paper"], 1.22) if t["mode"] == "sombre" else t["paper"]
    radius = t["radius"]
    rg = t["rg"]
    bleu_action = t["bleu_action"]
    accent = t["accent"]
    lime = t["lime"]
    surface = t["surface"]
    paper = t["paper"]
    tint = t["tint"]
    ink = t["ink"]
    muted = t["muted"]
    line = t["line"]
    rg_fonce = _ajuster(rg, 0.45)

    return f"""<style>
:root {{
    --rg:{rg}!important;
    --bleu-action:{bleu_action}!important;
    --accent:{accent}!important;
    --lime:{lime}!important;
    --surface:{surface}!important;
    --paper:{paper}!important;
    --tint:{tint}!important;
    --ink:{ink}!important;
    --muted:{muted}!important;
    --line:{line}!important;
    --bord:{line}!important;
    --nuit:{ink}!important;
    --doux:{muted}!important;
    --bleu:{lime}!important;
    --radius:{radius}px!important;
    --font:{police_css}!important;
    --sky:linear-gradient(130deg,{tint},{surface})!important;
    --primary-color:{bleu_action}!important;
    --background-color:{surface}!important;
    --secondary-background-color:{paper}!important;
    --text-color:{ink}!important;
}}

/* Fond global et typographie */
body,
body .stApp,
body .stApp [data-testid="stAppViewContainer"],
body .stApp [data-testid="stMain"] {{
    background:{surface}!important;
    color:{ink}!important;
    font-family:{police_css}!important;
}}
body [data-testid="stMainBlockContainer"] {{
    background:transparent!important;
    border-color:{line}!important;
}}
.stApp :is(p,h1,h2,h3,h4,h5,h6,label,li,small,[data-testid="stText"],[data-testid="stMarkdownContainer"],[data-testid="stWidgetLabel"]) {{
    color:{ink};
    font-family:{police_css};
}}
.stApp [data-testid="stCaptionContainer"] p,
.stApp .rg-meta,
.stApp .contexte,
.stApp .mini-stats,
.stApp .byline {{
    color:{muted}!important;
}}

/* Barre de navigation */
.stApp .st-key-navigation {{
    background:{paper}!important;
    box-shadow:0 1px 0 {line},0 0 0 100vmax {paper}!important;
    border-bottom-color:{line}!important;
}}
.stApp .st-key-identite a[data-testid] p {{
    color:{rg}!important;
}}
.stApp .st-key-navigation .st-key-onglets :is([data-testid="stPageLink-NavLink"],button[kind]) {{
    background:transparent!important;
    color:{ink}!important;
}}
.stApp .st-key-navigation .st-key-onglets :is([data-testid="stPageLink-NavLink"],button[kind]):hover {{
    background:{tint}!important;
}}
.stApp .st-key-navigation .st-key-onglets .st-key-selection [data-testid="stPageLink-NavLink"]:is(a),
.stApp .st-key-navigation .st-key-onglets .st-key-selection [data-testid="stPageLink-NavLink"] span,
.stApp .st-key-navigation .st-key-onglets [class*="st-key-analyse_active_"] button[kind] {{
    background:transparent!important;
    color:{rg}!important;
}}
.stApp .st-key-navigation .st-key-onglets .st-key-selection,
.stApp .st-key-navigation .st-key-onglets [class*="st-key-analyse_active_"] {{
    border-bottom:3px solid {rg}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis button[kind] {{
    background:transparent!important;
    color:{ink}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis button[kind]:hover {{
    background:{tint}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis .st-key-loupe button[kind] {{
    background:{surface}!important;
    color:{muted}!important;
    border:1px solid {line}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis .st-key-assistant button[kind] {{
    background:{tint}!important;
    color:{accent}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis .st-key-compte button[kind] {{
    background:{tint}!important;
    color:{accent}!important;
    border:2px solid {rg}!important;
}}
.stApp .st-key-navigation .st-key-raccourcis .st-key-nav_nouveau button[kind] {{
    background:{bleu_action}!important;
    color:{texte_btn}!important;
}}

/* Cartes, panneaux et blocs */
.stApp :is(
    .metric,
    .chiffre,
    .profils,
    .commentaire,
    .st-key-recents,
    .st-key-classement,
    .st-key-chercheurs_actifs,
    .st-key-partenaires,
    [class*="st-key-reseau_"],
    [class*="st-key-actualite_"]
),
.stApp [data-testid="stMain"] [data-testid="stVerticalBlock"]:is(
    [class*="st-key-carte_"],
    [class*="st-key-post_"],
    .st-key-focus_fil
),
.stApp [data-testid="stExpander"] details {{
    background:{paper}!important;
    color:{ink}!important;
    border:1px solid {line}!important;
    border-radius:{radius}px!important;
}}
.stApp .identite-profil {{
    background:linear-gradient({rg} 62px,transparent 62px)!important;
}}
.stApp .st-key-une {{
    background:var(--reseau) right -22px center / 43% auto no-repeat,linear-gradient(110deg,{rg_fonce} 30%,{rg})!important;
    border-radius:{radius}px!important;
}}
.stApp .st-key-une .etiquettes span {{
    background:{rg_fonce}!important;
    color:#ffffff!important;
}}
.stApp .st-key-une .st-key-a_lire button[kind] {{
    background:{lime}!important;
    color:{texte_lime}!important;
}}
.stApp .st-key-recents [class*="st-key-ligne_"] {{
    background:{surface}!important;
    color:{ink}!important;
    border-radius:{max(4, radius - 2)}px!important;
}}
.stApp .st-key-recents .st-key-ligne_0,
.stApp .st-key-recents .st-key-ligne_0 small {{
    background:{tint}!important;
    color:{ink}!important;
}}
.stApp .chiffre small,
.stApp .chiffre .symbol,
.stApp .notice-source b,
.stApp .badges span,
.stApp .rg-type span,
.stApp [data-testid="stMain"] [class*="st-key-actualite_"] .rg-type span {{
    background:{tint}!important;
    color:{accent}!important;
}}
.stApp .rg-stat b,
.stApp .score,
.stApp .surtitle,
.stApp .st-key-raccourcis_accueil [data-testid="stPageLink-NavLink"],
.stApp [class*="st-key-reseau_"] a[data-testid],
.stApp [class*="st-key-actualite_"] a[data-testid] {{
    color:{accent}!important;
}}

/* Boutons */
.stApp [data-testid="stMain"] button[kind],
.stApp [data-testid="stDialog"] button[kind] {{
    background:{btn_sec_bg};
    color:{ink};
    border:1px solid {line};
    border-radius:{max(6, radius)}px;
}}
.stApp [data-testid="stMain"] button[kind]:hover,
.stApp [data-testid="stDialog"] button[kind]:hover {{
    background:{tint};
    color:{ink};
    border-color:{rg};
}}
.stApp [data-testid="stMain"] button[kind="secondary"],
.stApp [data-testid="stDialog"] button[kind="secondary"] {{
    background:{btn_sec_bg}!important;
    color:{ink}!important;
    border:1px solid {line}!important;
    border-radius:{max(6, radius)}px!important;
}}
.stApp [data-testid="stMain"] button[kind="secondary"] p,
.stApp [data-testid="stMain"] button[kind="secondary"] [data-testid="stIconMaterial"] {{
    color:{ink}!important;
}}
.stApp [data-testid="stMain"] button[kind="secondary"]:hover,
.stApp [data-testid="stDialog"] button[kind="secondary"]:hover {{
    background:{tint}!important;
    color:{ink}!important;
    border-color:{rg}!important;
}}
.stApp [data-testid="stMain"] button[kind*="primary" i],
body :is([data-testid="stMain"],[data-testid="stDialog"]) button[kind*="primary" i],
.stApp .st-key-haut_fil button[kind] {{
    background:{bleu_action}!important;
    color:{texte_btn}!important;
    border-color:{bleu_action}!important;
}}
.stApp [data-testid="stMain"] button[kind*="primary" i]:hover,
body :is([data-testid="stMain"],[data-testid="stDialog"]) button[kind*="primary" i]:hover,
.stApp .st-key-haut_fil button[kind]:hover {{
    background:{hover_btn}!important;
    color:{texte_btn}!important;
}}
.stApp [data-testid="stMain"] button[kind*="primary" i] p,
.stApp [data-testid="stMain"] button[kind*="primary" i] [data-testid="stIconMaterial"] {{
    color:{texte_btn}!important;
}}
.stApp [data-testid="stMain"] button[kind="tertiary"] {{
    background:transparent!important;
    border-color:transparent!important;
}}

/* Onglets Streamlit, radios et segmented controls */
.stApp [data-testid="stMain"] [role="radio"],
.stApp [data-testid="stMain"] [data-testid="stButtonGroup"] button[role="radio"] {{
    background:{input_bg}!important;
    color:{ink}!important;
    border:1px solid {line}!important;
}}
.stApp [data-testid="stMain"] [role="radio"][aria-checked="true"],
.stApp [data-testid="stMain"] [role="radiogroup"] button[role="radio"][aria-checked="true"],
.stApp [data-testid="stMain"] [data-testid="stButtonGroup"] button[aria-checked="true"],
.stApp [data-testid="stMain"] [data-testid="stButtonGroup"] button[aria-pressed="true"] {{
    background:{bleu_action}!important;
    border-color:{bleu_action}!important;
    color:{texte_btn}!important;
}}
.stApp [data-testid="stMain"] [role="radio"][aria-checked="true"] p,
.stApp [data-testid="stMain"] [data-testid="stButtonGroup"] button[aria-pressed="true"] p {{
    color:{texte_btn}!important;
}}
.stApp [data-baseweb="tab-list"] {{
    border-bottom-color:{line}!important;
}}
.stApp [data-baseweb="tab"],
.stApp [data-baseweb="tab"] p,
.stApp button[role="tab"],
.stApp button[role="tab"] p {{
    color:{muted}!important;
    background:transparent!important;
}}
.stApp [data-baseweb="tab"][aria-selected="true"],
.stApp [data-baseweb="tab"][aria-selected="true"] p,
.stApp button[role="tab"][aria-selected="true"],
.stApp button[role="tab"][aria-selected="true"] p {{
    color:{rg}!important;
}}
.stApp [data-baseweb="tab-highlight"] {{
    background-color:{rg}!important;
}}
.stApp [data-testid="stMain"] .st-key-actualites button[role="radio"] {{
    background:transparent!important;
    border:0!important;
    color:{muted}!important;
}}
.stApp [data-testid="stMain"] .st-key-actualites button[role="radio"][aria-checked="true"] {{
    background:transparent!important;
    color:{accent}!important;
    border-bottom:3px solid {accent}!important;
}}

/* Champs de formulaire, expanders, progress */
.stApp [data-testid="stMain"] :is(
    [data-testid="stSelectbox"] .react-aria-ComboBox>div,
    [data-testid="stTextInputRootElement"],
    [data-testid="stTextAreaRootElement"],
    [data-testid="stExpander"] summary,
    [data-testid="stNumberInput"] input,
    [data-testid="stNumberInput"] [data-baseweb="input"],
    [data-testid="stMultiSelect"] .react-aria-ComboBox>[role="group"],
    [data-testid="stFileUploaderDropzone"]
) {{
    background:{input_bg}!important;
    color:{ink}!important;
    border-color:{line}!important;
}}
.stApp [data-testid="stMain"] :is(input,textarea) {{
    color:{ink}!important;
    -webkit-text-fill-color:{ink}!important;
}}
.stApp [data-testid="stMain"] :is(input,textarea)::placeholder {{
    color:{muted}!important;
    -webkit-text-fill-color:{muted}!important;
}}
.stApp [data-testid="stMain"] [data-testid="stProgress"] [role="progressbar"]>div>div {{
    background:{rg}!important;
}}

/* Popovers & Dialogs */
body [data-baseweb="popover"] > div,
body [data-testid="stPopoverBody"] {{
    background:{paper}!important;
    color:{ink}!important;
    border-color:{line}!important;
}}
body [data-testid="stPopoverBody"] :is(p,h3,small,span,button) {{
    color:{ink};
}}
body [data-testid="stPopoverBody"] button[kind*="primary" i] {{
    background:{bleu_action}!important;
    color:{texte_btn}!important;
}}
body [data-testid="stPopoverBody"] button[kind*="primary" i] * {{
    color:{texte_btn}!important;
}}
body [data-testid="stMain"] .bulle.demande {{
    background:{bleu_action}!important;
    color:{texte_btn}!important;
}}
body [data-testid="stMain"] .bulle.reponse {{
    background:{tint}!important;
    color:{ink}!important;
}}
.stApp .st-key-reseau_themes button[kind] {{
    background:{tint}!important;
    color:{accent}!important;
    border-color:transparent!important;
}}
.stApp [data-testid="stMain"] .st-key-partager_travail button[kind] {{
    background:{surface}!important;
    color:{muted}!important;
    border-color:{line}!important;
}}
.stApp [data-testid="stMain"] :is([class*="st-key-signature_"],[class*="st-key-auteur_"]) button[kind],
.stApp [data-testid="stMain"] [class*="st-key-ouvrir_pdf_"] button[kind] {{
    background:{paper}!important;
    color:{accent}!important;
    border-color:{accent}!important;
}}
</style>"""
