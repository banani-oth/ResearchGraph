"""Échanges locaux entre membres, éventuellement reliés à une publication."""
from html import escape
from bson import ObjectId
import streamlit as st
from config.mongodb import db
from services.actions import moi
from services.dashboard_ui import titre, normaliser
from services.libre_acces import index_ouvert
from services.social import membres, maintenant

titre("Questions scientifiques")
catalogue = index_ouvert()
article = st.query_params.get("article")
cible = st.query_params.get("question")
personnes = membres(db)
if article not in catalogue:
    article = None
if article or cible:
    st.page_link("pages/Questions.py",label="Toutes les questions",icon=":material/arrow_back:")
if article:
    st.page_link("pages/1_Publications.py",label=catalogue[article]["titre"],query_params={"article":article},icon=":material/article:")

def signature(objet):
    nom = personnes.get(objet["compte_id"],{}).get("nom","Membre")
    st.caption(f'{nom} · {objet["date"]:%d/%m/%Y}')

if not cible:
    with st.expander("Poser une question",expanded=bool(article or st.query_params.get("poser"))):
        with st.form("nouvelle_question",border=False,enter_to_submit=False):
            nom = st.text_input("Votre question",max_chars=220,placeholder="Quels critères utiliser pour comparer deux graphes ?")
            corps = st.text_area("Contexte et précisions",max_chars=3000)
            choix = [None,*catalogue]
            papier = st.selectbox("Article associé (facultatif)",choix,index=choix.index(article),
                                  format_func=lambda k:catalogue[k]["titre"] if k else "Sans article")
            if st.form_submit_button("Publier la question",type="primary"):
                if len(nom.strip())<8:
                    st.error("Précisez votre question en huit caractères minimum.")
                else:
                    cle = db.questions.insert_one({"titre":nom.strip(),"details":corps.strip(),"article":papier,
                          "compte_id":moi(),"date":maintenant(),"reponses":[]}).inserted_id
                    st.query_params.from_dict({"question":str(cle)})
                    st.rerun()
recherche = "" if cible else normaliser(st.text_input("Rechercher une question", icon=":material/search:"))
filtre = ({"_id":ObjectId(cible) if ObjectId.is_valid(cible) else None} if cible else {"article":article} if article else {})
trouve = False
for q in db.questions.find(filtre).sort("_id",-1):
    if recherche and recherche not in normaliser(q["titre"]+" "+q["details"]):
        continue
    trouve = True
    k = str(q["_id"])
    with st.container(key="reseau_question_"+k):
        signature(q)
        st.html('<h3>'+escape(q["titre"])+'</h3>')
        if q["details"]:
            st.text(q["details"])
        if q.get("article") in catalogue and not article:
            st.page_link("pages/1_Publications.py",label=catalogue[q["article"]]["titre"],query_params={"article":q["article"]})
        with st.expander(f"Répondre · {len(q['reponses'])} réponse(s)",expanded=bool(cible)):
            for rep in q["reponses"]:
                signature(rep)
                st.text(rep["texte"])
            with st.form("reponse_"+k,border=False,enter_to_submit=False,clear_on_submit=True):
                texte = st.text_area("Votre réponse",key="texte_"+k,max_chars=3000)
                if st.form_submit_button("Envoyer la réponse",type="primary"):
                    if texte.strip():
                        db.questions.update_one({"_id":q["_id"]},{"$push":{"reponses":{"texte":texte.strip(),
                                  "compte_id":moi(),"date":maintenant()}}})
                        st.query_params.from_dict({"question":k})
                        st.rerun()
                    else:
                        st.error("Écrivez une réponse avant l’envoi.")
if not trouve:
    st.info("Aucune question trouvée." if recherche or cible else "Aucune question pour le moment.")
