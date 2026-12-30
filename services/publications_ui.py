"""Lecture des éditions originales et filtres communs aux trois sources."""
from html import escape
from importlib.util import find_spec

import streamlit as st

from services.actions import favori, reaction, citer
from services.exports import telecharger
from services.lecture import extraire_pdf
from services.libre_acces import index_ouvert, rechercher_ouverts, document
from services.assistant import normaliser
from services.visuels import balise_image, photo_oa


def mots_cles(options, cle):
    valeurs = sorted(set(options), key=normaliser)
    with st.container(horizontal=True, key="choix_mots_"+cle, vertical_alignment="bottom"):
        selection = st.multiselect("Mots-clés", valeurs, key=cle+"_tags",
                                   placeholder="Choisir un ou plusieurs mots-clés…")
        mode = st.segmented_control("Correspondance", ["Tous les mots", "Au moins un"], key=cle+"_mode",
                                    default=None if cle+"_mode" in st.session_state else "Tous les mots", required=True)
    return selection, mode == "Tous les mots"


def etiquettes(p):
    st.html('<div class="keywords">' + "".join(f'<span>{escape(m)}</span>' for m in p["mots_cles"]) + '</div>')


def lire_pdf(p):
    try:
        contenu = document(p["id"])
    except (OSError, ValueError):
        st.warning("Le PDF local est indisponible. Ouvrez la version de l’éditeur.")
        st.link_button("Accéder à la publication", p["source"])
        return
    with st.container(horizontal=True, vertical_alignment="center", key="outils_lecture_oa"):
        st.download_button("Télécharger le PDF", contenu, file_name=p["id"]+".pdf", mime="application/pdf",
                           type="primary", on_click="ignore", icon=":material/download:")
        st.page_link("pages/9_Lecture.py", label="Discuter avec ce PDF", icon=":material/forum:",
                     query_params={"article": p["id"]})
        favori(p["id"], "oa_"+p["id"])
        reaction(p["id"], "oa_"+p["id"])
    rendu = find_spec("streamlit_pdf") is not None
    mode = st.segmented_control("Lecture", ["PDF original", "Texte par page"], default="PDF original",
                                required=True, label_visibility="collapsed", key="lecture_"+p["id"]) if rendu else "Texte par page"
    if mode == "PDF original":
        st.pdf(contenu, height=790, key="pdf_"+p["id"], alt=p["titre"])
    else:
        try:
            pages = extraire_pdf(contenu)
        except ValueError as exc:
            st.info(str(exc))
            return
        st.caption("Texte extrait automatiquement. La mise en page, les formules et les figures figurent dans le PDF original.")
        no = st.number_input("Page", 1, len(pages), key="no_oa_"+p["id"])
        st.html('<div class="texte-oa">' + escape(pages[no-1] or "Cette page ne contient pas de texte.") + '</div>')


def fiche_ouverte(p):
    st.page_link("pages/1_Publications.py", label="Retour aux publications", icon=":material/arrow_back:",
                 query_params={"source": "libre"})
    with st.container(key="carte_ouverte"):
        vignette_oa = balise_image(photo_oa(p["id"]), p["titre"], "fiche-cover-oa")
        with st.container(horizontal=True, vertical_alignment="top", gap="medium", key="entete_fiche_oa"):
            if vignette_oa:
                st.html(vignette_oa, width="content")
            with st.container(gap="small"):
                st.html(f'<div class="notice-source"><b>Accès libre</b> {escape(p["editeur"])} · {p["annee"]} · {p["nb_pages"]} pages · Anglais</div>'
                        f'<h1 class="paper-title">{escape(p["titre"])}</h1><div class="byline">{escape(", ".join(p["auteurs"]))}</div>')
                st.caption(p["revue"])
                st.markdown(f'[DOI {p["doi"]}](https://doi.org/{p["doi"]})　 ·　 [Page de l’éditeur]({p["source"]})　 ·　 [CC BY 4.0]({p["licence"]})')
                etiquettes(p)
        with st.container(horizontal=True, vertical_alignment="center", key="liens_article"):
            st.page_link("pages/Chercheurs.py", label="Profil de " + p["auteurs"][0], icon=":material/person:",
                         query_params={"auteur": p["auteurs"][0]})
            st.page_link("pages/Questions.py", label="Questions sur cet article", icon=":material/forum:",
                         query_params={"article": p["id"]})
        lire_pdf(p)
        citer(p["id"], p["titre"], p["auteurs"], p["annee"], p["revue"], p["doi"],
              p["volume"], p["numero"], p["pages"])
    associes = [a for a in index_ouvert().values() if a["id"] != p["id"] and set(a["mots_cles"]) & set(p["mots_cles"])]
    if associes:
        st.subheader("Sur le même sujet")
        for a in sorted(associes, key=lambda a: -len(set(a["mots_cles"]) & set(p["mots_cles"])))[:3]:
            st.page_link("pages/1_Publications.py", label=a["titre"], icon=":material/article:",
                         query_params={"article": a["id"]})


def reset_ouverts():
    for k in ("oa_tags", "oa_mode", "oa_texte", "oa_annee", "oa_editeur", "oa_tri", "filtres_oa", "oa_nombre"):
        st.session_state.pop(k, None)
    st.session_state.update(oa_tags=[], oa_mode="Tous les mots", oa_texte="", oa_annee=None, oa_editeur=None, oa_tri="Sélection")


def catalogue_ouvert():
    etat = st.session_state
    ensemble = list(index_ouvert().values())
    cles_oa = ("recherche_oa", "editeur_oa", "annee_oa", "tri_oa", "tags_oa")
    if any(k in st.query_params for k in cles_oa):
        reset_ouverts()
        if "recherche_oa" in st.query_params:
            etat.oa_texte = st.query_params["recherche_oa"]
        if "editeur_oa" in st.query_params:
            editeurs_dispos = {p["editeur"] for p in ensemble}
            cible_ed = st.query_params["editeur_oa"]
            match_ed = next((e for e in editeurs_dispos if normaliser(cible_ed) in normaliser(e)), None)
            if match_ed:
                etat.oa_editeur = match_ed
        if "annee_oa" in st.query_params:
            try:
                an = int(st.query_params["annee_oa"])
                if an in {p["annee"] for p in ensemble}:
                    etat.oa_annee = an
            except ValueError:
                pass
        if "tags_oa" in st.query_params:
            etat.oa_tags = [t.strip() for t in st.query_params["tags_oa"].split(",") if t.strip()]
        if "tri_oa" in st.query_params:
            mapping_tri = {"recent": "Plus récents", "titre": "Titre A à Z"}
            if st.query_params["tri_oa"] in mapping_tri:
                etat.oa_tri = mapping_tri[st.query_params["tri_oa"]]
        for k in cles_oa:
            st.query_params.pop(k, None)
    for k, v in etat.get("filtres_oa", {}).items():
        if k not in etat:
            etat[k] = v
    st.caption("Articles originaux en anglais, consultables hors ligne. Les mots-clés français ont été ajoutés par ResearchGraph.")
    with st.container(horizontal=True, key="recherche_oa", vertical_alignment="bottom"):
        q = st.text_input("Recherche", placeholder="Titre, auteur, DOI ou mot-clé…", icon=":material/search:", key="oa_texte")
        editeur = st.selectbox("Source", [None, *sorted({p["editeur"] for p in ensemble})],
                               format_func=lambda x: x or "Toutes les sources", key="oa_editeur", width=215)
        annee = st.selectbox("Année", [None, *sorted({p["annee"] for p in ensemble}, reverse=True)],
                             format_func=lambda x: str(x or "Toutes"), key="oa_annee", width=145)
        st.button("Effacer", icon=":material/filter_alt_off:", on_click=reset_ouverts)
    selection, tous = mots_cles((m for p in ensemble for m in p["mots_cles"]), "oa")
    resultat = rechercher_ouverts(q, selection, tous, editeur, annee)
    with st.container(horizontal=True, key="tri_catalogue", vertical_alignment="center"):
        st.subheader(f"{len(resultat)} article{'s' if len(resultat) != 1 else ''}")
        tri = st.selectbox("Ordre", ["Sélection", "Plus récents", "Titre A à Z"], key="oa_tri", label_visibility="collapsed", width=180)
        if tri == "Plus récents":
            resultat.sort(key=lambda p: -p["annee"])
        elif tri == "Titre A à Z":
            resultat.sort(key=lambda p: normaliser(p["titre"]))
        with st.container(width="content"):
            telecharger([{"Titre": p["titre"], "Auteurs": ", ".join(p["auteurs"]), "Année": p["annee"],
                          "DOI": p["doi"], "Mots-clés": ", ".join(p["mots_cles"])} for p in resultat],
                        "Bibliographie en accès libre", "bibliographie")
    filtres = {k: etat[k] for k in ("oa_tags","oa_mode","oa_texte","oa_annee","oa_editeur","oa_tri")}
    if filtres != etat.get("filtres_oa"):
        etat.oa_nombre = 6
    etat.filtres_oa = filtres
    if not resultat:
        st.info("Aucun résultat. Retirez un mot-clé, choisissez « Au moins un » ou effacez les filtres.")
    for p in resultat[:etat.oa_nombre]:
        ident = p["id"]
        vignette_oa = balise_image(photo_oa(ident), p["titre"], "notice-cover notice-cover-oa")
        with st.container(key="carte_notice_"+ident, border=True):
            with st.container(horizontal=True, vertical_alignment="top", gap="medium", key="corps_notice_"+ident):
                if vignette_oa:
                    st.html(vignette_oa, width="content")
                with st.container(gap="small"):
                    st.html(f'<div class="notice-source"><b>{p["annee"]}</b> {escape(p["editeur"])} · {p["nb_pages"]} pages · PDF intégral</div>')
                    st.page_link("pages/1_Publications.py", label=p["titre"], width="stretch", query_params={"article": ident},
                                 icon=":material/arrow_outward:", icon_position="right")
                    st.html('<div class="notice-auteurs">'+escape(", ".join(p["auteurs"]))+'</div>')
                    etiquettes(p)
                    with st.container(horizontal=True, vertical_alignment="center"):
                        if st.button("Lire l’article", type="primary", key="ouvrir_"+ident, icon=":material/menu_book:"):
                            st.switch_page("pages/1_Publications.py", query_params={"article": ident})
                        favori(ident, "liste_"+ident)
                        st.markdown(f'[DOI {p["doi"]}](https://doi.org/{p["doi"]})')
    if len(resultat) > etat.oa_nombre:
        if st.button("Afficher plus d’articles", width="stretch"):
            etat.oa_nombre += 6
            st.rerun()
