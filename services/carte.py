"""Leaflet 1.9.4 local, fonds NASA GIBS, OpenStreetMap et Natural Earth hors ligne."""

import json
from base64 import b64encode

import streamlit as st

from services.dashboard_ui import ASSETS


# Latitude et longitude approximatives des centres-villes du corpus (complétés par data/institutions.json).
CENTRES = {
    ("Casablanca", "Maroc"): (33.5731, -7.5898),
    ("Rabat", "Maroc"): (34.0209, -6.8416),
    ("Fès", "Maroc"): (34.0331, -5.0003),
    ("Marrakech", "Maroc"): (31.6295, -7.9811),
    ("Tanger", "Maroc"): (35.7595, -5.8340),
    ("Montréal", "Canada"): (45.5017, -73.5673),
    ("Lyon", "France"): (45.7640, 4.8357),
    ("Bruxelles", "Belgique"): (50.8503, 4.3517),
    ("Tunis", "Tunisie"): (36.8065, 10.1815),
    ("Dakar", "Sénégal"): (14.7167, -17.4677),
}
for _inst in json.loads((ASSETS.parent / "data" / "institutions.json").read_text(encoding="utf-8-sig")):
    if "lat" in _inst and "lon" in _inst and _inst.get("ville") and _inst.get("pays"):
        CENTRES.setdefault((_inst["ville"], _inst["pays"]), (_inst["lat"], _inst["lon"]))


@st.cache_data(show_spinner=False)
def fond_de_carte():
    # Natural Earth, Admin 0 Countries, 1:110m, contours arrondis au centième.
    # https://www.naturalearthdata.com/downloads/110m-cultural-vectors/110m-admin-0-countries/
    return json.loads((ASSETS / "monde.json").read_text(encoding="utf8"))


def fichier(nom):
    return (ASSETS / nom).read_text(encoding="utf8")


@st.cache_data(show_spinner=False)
def satellite():
    # NASA GIBS WMS · BlueMarble_ShadedRelief_Bathymetry, monde EPSG:3857, 2048 × 2048.
    return "data:image/jpeg;base64," + b64encode((ASSETS / "blue-marble.jpg").read_bytes()).decode()


# Le module est autonome, y compris lorsque les serveurs de tuiles sont inaccessibles.
carte = st.components.v2.component(
    "atlas_collaborations",
    html="""
    <section class="atlas">
      <div class="barre">
        <div role="group" aria-label="Niveau géographique">
          <button data-mode="pays" aria-pressed="true">Pays</button>
          <button data-mode="villes" aria-pressed="false">Villes</button>
        </div>
        <div role="group" aria-label="Fond de carte">
          <button data-fond="satellite" aria-pressed="true">Satellite</button>
          <button data-fond="plan" aria-pressed="false">Plan</button>
        </div>
      </div>
      <div class="cadre">
        <div class="map" aria-label="Carte interactive des collaborations"></div>
        <div class="outils">
          <button class="reseau" title="Recentrer sur les collaborations" aria-label="Recentrer">↺</button>
          <button class="monde">Monde entier</button>
          <button class="plein" title="Plein écran" aria-label="Plein écran">⛶</button>
        </div>
        <div class="etat" role="status" hidden></div>
      </div>
    </section>""",
    css=fichier("leaflet/leaflet.css") + "\n" + fichier("carte.css"),
    js="const L = (() => { const exports = {}, module = {exports};\n"
       + fichier("leaflet/leaflet.js") + "\nreturn exports.noConflict(); })();\n" + fichier("carte.js"),
)


def reseau(stats, liens, coords):
    points = []
    index = {}
    for lieu, valeurs in stats.items():
        if lieu not in coords:
            continue
        index[lieu] = len(points)
        nom, pays = lieu if isinstance(lieu, tuple) else (lieu, "")
        points.append({"nom": nom, "pays": pays, "position": coords[lieu], **valeurs})
    arcs = [[index[a], index[b], len(ids)] for (a, b), ids in liens.items() if a in index and b in index]
    return {"points": points, "arcs": arcs}


def afficher_carte(classement, paires, villes, liaisons):
    fond = fond_de_carte()
    coordonnees = {nom: zone["point"][::-1] for nom, zone in fond.items()}
    # Ancrer le Canada près des chercheurs, plutôt que dans le Grand Nord.
    coordonnees["Canada"] = CENTRES["Montréal", "Canada"]
    absents = sorted(set(classement) - fond.keys())
    absents.extend(f"{v} ({p})" for v, p in villes if (v, p) not in CENTRES)
    if absents:
        st.warning("Lieux sans coordonnées · " + ", ".join(absents))
    carte(data={
        "satellite": satellite(),
        "contours": [anneau for zone in fond.values() for anneau in zone["rings"]],
        "pays": reseau(classement, paires, coordonnees),
        "villes": reseau(villes, liaisons, CENTRES),
    }, height=530)
