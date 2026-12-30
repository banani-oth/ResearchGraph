"""Visuels de couverture pour chaque article (Accès libre, Dépôts membres, Catalogue)."""
from base64 import b64encode
from functools import lru_cache
from hashlib import sha256
from html import escape
import math

from services.libre_acces import DOSSIER

# Palettes éditoriales distinctes pour les 20 thématiques du catalogue.
PALETTES = {
    "T001": ("#0f3d4c", "#1c7c8e", "#8ce8e1", "neural"),      # Intelligence artificielle
    "T002": ("#1b2f5b", "#3961b3", "#a7c8ff", "grid"),        # Machine learning
    "T003": ("#2b1e58", "#6246b5", "#cbbdff", "layers"),      # Deep learning
    "T004": ("#183a37", "#2d7d6e", "#9debd3", "bars"),        # Big data
    "T005": ("#2a1c2e", "#7a304d", "#ffb3c6", "shield"),      # Cybersécurité
    "T006": ("#143652", "#2673a8", "#9edaff", "cloud"),       # Cloud computing
    "T007": ("#1b3b2d", "#337c59", "#a3ecc0", "orbit"),       # Internet des objets
    "T008": ("#263238", "#4d6774", "#b8dce6", "hex"),         # Robotique
    "T009": ("#2f2414", "#8a6220", "#ffe09a", "chain"),       # Blockchain
    "T010": ("#133c42", "#217f82", "#8bf0e6", "wave"),        # Data science
    "T011": ("#1e2a4a", "#3d5fa0", "#b2caff", "network"),     # Réseaux informatiques
    "T012": ("#26243b", "#564f94", "#ccc6ff", "stack"),       # Bases de données
    "T013": ("#1e3440", "#2f748f", "#9de3ff", "lens"),        # Vision par ordinateur
    "T014": ("#3a2039", "#8c3d7b", "#f9bce6", "speech"),      # Traitement du langage naturel
    "T015": ("#22332a", "#3e6f56", "#b2ecc8", "brackets"),    # Génie logiciel
    "T016": ("#1a1e47", "#4845ab", "#c4c6ff", "quantum"),     # Informatique quantique
    "T017": ("#21333b", "#3c6f82", "#a9dfed", "cluster"),     # Systèmes distribués
    "T018": ("#362140", "#7e3d94", "#e7bcf7", "prism"),       # Réalité virtuelle
    "T019": ("#2c2d1d", "#6e7232", "#e2ea9e", "chip"),        # Systèmes embarqués
    "T020": ("#103b33", "#1d7a63", "#91f0cf", "helix"),       # Bioinformatique
}


def _seed(ident):
    digest = sha256(str(ident or "RG").encode("utf-8")).digest()
    return [b / 255.0 for b in digest]


def _motif_svg(motif, accent, s):
    cx = 132 + (s[0] - 0.5) * 32
    cy = 78 + (s[1] - 0.5) * 20
    if motif == "neural":
        pts = [(48 + i * 56, 36 + ((s[i + 2] - 0.5) * 26) + (j * 36))
               for i in range(4) for j in range(3)]
        edges = [
            f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[j][0]:.1f}" y2="{pts[j][1]:.1f}" '
            f'stroke="{accent}" stroke-opacity="0.34" stroke-width="1.3"/>'
            for i in range(len(pts)) for j in range(len(pts))
            if pts[j][0] - pts[i][0] == 56 and abs(pts[j][1] - pts[i][1]) < 62
        ]
        nodes = [
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 + s[(i + 5) % 24] * 4:.1f}" '
            f'fill="{accent}" fill-opacity="{0.55 + s[i % 16] * 0.4:.2f}"/>'
            for i, (x, y) in enumerate(pts)
        ]
        return "".join(edges + nodes)
    if motif == "helix":
        elems = []
        for i in range(14):
            t = i * 0.48 + s[0] * 3
            x = 28 + i * 16
            y1 = 76 + math.sin(t) * 34
            y2 = 76 - math.sin(t) * 34
            elems.append(f'<line x1="{x}" y1="{y1:.1f}" x2="{x}" y2="{y2:.1f}" stroke="{accent}" stroke-opacity="0.38" stroke-width="1.6"/>')
            elems.append(f'<circle cx="{x}" cy="{y1:.1f}" r="4.2" fill="{accent}" fill-opacity="0.88"/>')
            elems.append(f'<circle cx="{x}" cy="{y2:.1f}" r="4.2" fill="#ffffff" fill-opacity="0.65"/>')
        return "".join(elems)
    if motif in ("quantum", "orbit"):
        elems = [f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="8" fill="{accent}" fill-opacity="0.9"/>']
        for i in range(3):
            rx = 34 + i * 24 + s[i + 2] * 10
            ry = 16 + i * 11
            rot = int(i * 55 + s[i + 5] * 45)
            elems.append(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" '
                         f'transform="rotate({rot} {cx:.1f} {cy:.1f})" fill="none" stroke="{accent}" '
                         f'stroke-opacity="{0.7 - i * 0.16:.2f}" stroke-width="1.6"/>')
        for i in range(5):
            ang = s[i + 8] * math.tau
            px = cx + math.cos(ang) * (34 + i * 12)
            py = cy + math.sin(ang) * (20 + i * 7)
            elems.append(f'<circle cx="{px:.1f}" cy="{py:.1f}" r="4.2" fill="#ffffff" fill-opacity="0.85"/>')
        return "".join(elems)
    if motif == "bars":
        elems = []
        for i in range(10):
            h = 22 + s[i + 1] * 86
            x = 26 + i * 22
            elems.append(f'<rect x="{x}" y="{134 - h:.1f}" width="14" height="{h:.1f}" rx="4" '
                         f'fill="{accent}" fill-opacity="{0.35 + (i % 3) * 0.22:.2f}"/>')
        pts = " ".join(f"{33 + i * 22},{124 - (20 + s[i + 11] * 78):.1f}" for i in range(10))
        elems.append(f'<polyline points="{pts}" fill="none" stroke="#ffffff" stroke-opacity="0.8" stroke-width="2"/>')
        return "".join(elems)
    if motif == "wave":
        elems = []
        for j in range(4):
            phase = s[j] * math.tau
            amp = 14 + s[j + 4] * 22
            pts = " ".join(
                f"{x},{78 + (j - 1.5) * 14 + math.sin(x * 0.045 + phase) * amp:.1f}"
                for x in range(0, 270, 12)
            )
            elems.append(f'<polyline points="{pts}" fill="none" stroke="{accent}" '
                         f'stroke-opacity="{0.35 + j * 0.18:.2f}" stroke-width="2.2"/>')
        return "".join(elems)
    if motif == "shield":
        return (
            f'<path d="M132 24 L182 44 L176 92 C172 118 152 134 132 142 C112 134 92 118 88 92 L82 44 Z" '
            f'fill="{accent}" fill-opacity="0.16" stroke="{accent}" stroke-width="2.2"/>'
            f'<path d="M132 42 L166 56 L162 88 C159 106 146 118 132 124 C118 118 105 106 102 88 L98 56 Z" '
            f'fill="none" stroke="#ffffff" stroke-opacity="0.55" stroke-width="1.4"/>'
            f'<circle cx="132" cy="80" r="{9 + s[0] * 4:.1f}" fill="{accent}" fill-opacity="0.85"/>'
        )
    if motif == "stack":
        elems = []
        for i in range(4):
            y = 36 + i * 24
            op = 0.25 + (3 - i) * 0.17
            elems.append(f'<ellipse cx="132" cy="{y}" rx="64" ry="13" fill="{accent}" fill-opacity="{op:.2f}" stroke="#ffffff" stroke-opacity="0.45" stroke-width="1.2"/>')
        return "".join(elems)
    if motif == "cloud":
        return (
            f'<circle cx="96" cy="88" r="28" fill="{accent}" fill-opacity="0.28"/>'
            f'<circle cx="132" cy="68" r="36" fill="{accent}" fill-opacity="0.34"/>'
            f'<circle cx="170" cy="88" r="26" fill="{accent}" fill-opacity="0.28"/>'
            f'<rect x="78" y="84" width="110" height="32" rx="16" fill="{accent}" fill-opacity="0.45"/>'
            f'<line x1="90" y1="128" x2="176" y2="128" stroke="#ffffff" stroke-opacity="0.55" stroke-width="2" stroke-dasharray="6 6"/>'
        )
    if motif in ("hex", "chain", "prism"):
        elems = []
        for i in range(3):
            ox = 72 + i * 58
            oy = 78 + (s[i + 2] - 0.5) * 26
            r = 24 + (i % 2) * 4
            pts = " ".join(f"{ox + math.cos(k * math.pi / 3) * r:.1f},{oy + math.sin(k * math.pi / 3) * r:.1f}" for k in range(6))
            elems.append(f'<polygon points="{pts}" fill="{accent}" fill-opacity="{0.18 + i * 0.1:.2f}" stroke="{accent}" stroke-opacity="0.85" stroke-width="1.8"/>')
        elems.append(f'<line x1="96" y1="78" x2="164" y2="78" stroke="#ffffff" stroke-opacity="0.5" stroke-width="1.5"/>')
        return "".join(elems)
    if motif == "lens":
        elems = [
            f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="none" stroke="{accent}" '
            f'stroke-opacity="{0.85 - i * 0.2:.2f}" stroke-width="{2.2 - i * 0.4:.1f}"/>'
            for i, r in enumerate((18, 36, 54, 72))
        ]
        elems.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="6" fill="#ffffff" fill-opacity="0.9"/>')
        return "".join(elems)
    if motif == "speech":
        elems = []
        for i in range(13):
            h = 12 + abs(math.sin(i * 0.7 + s[0] * 3)) * 58
            x = 34 + i * 16
            elems.append(f'<rect x="{x}" y="{78 - h / 2:.1f}" width="8" height="{h:.1f}" rx="4" '
                         f'fill="{accent}" fill-opacity="{0.45 + (i % 2) * 0.35:.2f}"/>')
        return "".join(elems)
    if motif == "brackets":
        return (
            f'<path d="M98 44 L66 78 L98 112" fill="none" stroke="{accent}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="M166 44 L198 78 L166 112" fill="none" stroke="{accent}" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<line x1="142" y1="36" x2="122" y2="120" stroke="#ffffff" stroke-opacity="0.82" stroke-width="5" stroke-linecap="round"/>'
        )
    if motif == "chip":
        elems = [f'<rect x="92" y="42" width="80" height="72" rx="12" fill="{accent}" fill-opacity="0.22" stroke="{accent}" stroke-width="2.2"/>',
                 f'<rect x="108" y="58" width="48" height="40" rx="6" fill="{accent}" fill-opacity="0.45"/>']
        for i in range(4):
            p = 54 + i * 16
            elems.append(f'<line x1="72" y1="{p}" x2="92" y2="{p}" stroke="#ffffff" stroke-opacity="0.65" stroke-width="2"/>')
            elems.append(f'<line x1="172" y1="{p}" x2="192" y2="{p}" stroke="#ffffff" stroke-opacity="0.65" stroke-width="2"/>')
        return "".join(elems)
    # Réseau / grille / cluster par défaut (unique par graine).
    pts = [(28 + s[i * 2] * 204, 24 + s[i * 2 + 1] * 108) for i in range(10)]
    edges = [
        f'<line x1="{pts[i][0]:.1f}" y1="{pts[i][1]:.1f}" x2="{pts[j][0]:.1f}" y2="{pts[j][1]:.1f}" '
        f'stroke="{accent}" stroke-opacity="0.4" stroke-width="1.4"/>'
        for i in range(len(pts)) for j in range(i + 1, len(pts))
        if math.hypot(pts[i][0] - pts[j][0], pts[i][1] - pts[j][1]) < 92
    ]
    nodes = [
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{4 + s[(i + 10) % 30] * 6:.1f}" '
        f'fill="{"#ffffff" if i % 4 == 0 else accent}" fill-opacity="{0.65 + s[i] * 0.3:.2f}"/>'
        for i, (x, y) in enumerate(pts)
    ]
    return "".join(edges + nodes)


@lru_cache(maxsize=64)
def photo_oa(ident):
    """Data URI de la première page réelle d'un PDF en accès libre."""
    chemin = DOSSIER / (ident[3:] + ".png")
    if not chemin.is_file():
        return ""
    return "data:image/png;base64," + b64encode(chemin.read_bytes()).decode()


@lru_cache(maxsize=512)
def photo_theme(theme_id, ident="", theme_nom="", annee=None):
    """Couverture vectorielle unique par article, aux couleurs de sa thématique."""
    c1, c2, accent, motif = PALETTES.get(theme_id, ("#143642", "#286e7a", "#9cebe0", "network"))
    s = _seed(f"{theme_id}:{ident}")
    label = (theme_nom or "Recherche").strip()
    if len(label) > 26:
        label = label[:24].rstrip() + "…"
    etiquette = escape(label)
    badge = f'{escape(str(annee))}' if annee else escape(str(ident)[:6] if ident else "RG")
    deg = int(115 + s[0] * 45)
    motif_html = _motif_svg(motif, accent, s)
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 264 176" preserveAspectRatio="xMidYMid slice">'
        f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1" gradientTransform="rotate({deg % 90} 0.5 0.5)">'
        f'<stop offset="0%" stop-color="{c1}"/><stop offset="100%" stop-color="{c2}"/></linearGradient></defs>'
        f'<rect width="264" height="176" fill="url(#g)"/>'
        f'<circle cx="{int(40 + s[3] * 180)}" cy="{int(30 + s[4] * 110)}" r="74" fill="{accent}" fill-opacity="0.08"/>'
        f'{motif_html}'
        f'<rect x="14" y="138" width="236" height="26" rx="7" fill="#081519" fill-opacity="0.52"/>'
        f'<text x="24" y="155" font-family="Segoe UI, Arial, sans-serif" font-size="11.5" font-weight="600" fill="#f3fbfa">{etiquette}</text>'
        f'<text x="240" y="155" text-anchor="end" font-family="Segoe UI, Arial, sans-serif" font-size="11" font-weight="700" fill="{accent}">{badge}</text>'
        f'</svg>'
    )
    return "data:image/svg+xml;base64," + b64encode(svg.encode("utf-8")).decode()


def photo_depot(couverture, theme_id, ident="", theme_nom="", annee=None):
    """Photo envoyée par l'auteur, ou couverture thématique unique par défaut."""
    if couverture:
        return "data:image/webp;base64," + b64encode(couverture).decode()
    return photo_theme(theme_id, ident, theme_nom, annee)


def balise_image(src, alt="", classe="article-cover"):
    if not src:
        return ""
    return f'<img class="{escape(classe)}" alt="{escape(alt)}" src="{src}">'
