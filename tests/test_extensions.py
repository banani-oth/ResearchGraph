"""Vérifications reproductibles, hors ligne, sans compte ni base de production."""
from io import BytesIO
import json
from pathlib import Path
import unittest

import networkx as nx
from openpyxl import load_workbook
from reportlab.pdfgen.canvas import Canvas

from algorithms.graphes import construire_citations, construire_collaborations
from services.assistant import repondre
from services.exports import excel, pdf
from services.lecture import bref, citation, extraire_pdf, passages, proposer, rechercher, similaires
from services.reseau import chemin, chronologie, classement, graphe_lecture, predire

DATA = Path(__file__).resolve().parents[1] / "data"


class TestCatalogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tables = {}
        for nom in ("chercheurs", "publications", "thematiques", "institutions", "revues"):
            docs = json.loads((DATA / (nom+".json")).read_text(encoding="utf-8-sig"))
            cls.tables[nom] = {d["id"]: d for d in docs}
        cls.articles = cls.tables["publications"].values()
        cls.cites = construire_citations(cls.articles)
        cls.graphe = construire_collaborations(cls.tables["chercheurs"].values(), [
            {"auteurs": [a["id"] for a in p["auteurs"]], "themes": [p["thematique_id"]]}
            for p in cls.articles
        ])

    def test_graphe_chronologique(self):
        frames = chronologie(self.tables, self.graphe)["frames"]
        self.assertEqual([f["year"] for f in frames], list(range(2016, 2027)))
        for f in frames:
            self.assertEqual(f["count"], sum(p["annee"] <= f["year"] for p in self.articles))
        self.assertEqual({(a, b): w for a, b, w in frames[-1]["edges"]},
                         {tuple(sorted([a,b])): w for a,b,w in self.graphe.edges(data="weight")})
        self.assertGreater(self.cites.number_of_edges(), 1000)
        self.assertEqual(len(self.tables["chercheurs"]), 100)

    def test_chemin_et_predictions(self):
        route, liens = chemin(self.graphe, "C001", "C002", self.articles)
        self.assertEqual(len(liens), nx.shortest_path_length(self.graphe, "C001", "C002"))
        self.assertEqual(route[0], "C001")
        self.assertTrue(all(len(p) == self.graphe[a][b]["weight"] for a,b,p in liens))
        suggestions = predire(self.graphe, "C001")
        self.assertTrue(suggestions)
        for ligne in suggestions:
            self.assertNotIn(ligne["ID"], {"C001", *self.graphe["C001"]})
            self.assertTrue(0 < ligne["Score / 100"] <= 100)
        g = nx.empty_graph(2)
        self.assertEqual(chemin(g,0,1,[]), ([], []))

    def test_scene(self):
        scene = graphe_lecture(self.tables, self.cites, "C001")
        ids = {n[0] for n in scene["nodes"]}
        self.assertIn("C001", ids)
        self.assertTrue(all(len(n) == 6 for n in scene["nodes"]))
        self.assertTrue(all(a in ids and b in ids for a,b,_ in scene["edges"]))
        for a,b,typ in scene["edges"]:
            if typ == "Cite":
                self.assertTrue(self.cites.has_edge(a, b))

    def test_classement_sans_double_compte(self):
        org = self.tables["institutions"]
        chercheurs = self.tables["chercheurs"]
        for ligne in classement(self.tables, self.cites, "Pays", 2024):
            attendus = [p for p in self.articles if p["annee"] == 2024 and any(
                org[chercheurs[a["id"]]["institution_id"]]["pays"] == ligne["Nom"] for a in p["auteurs"])]
            self.assertEqual(ligne["Publications"], len(attendus))
            self.assertEqual(ligne["Citations"], sum(self.cites.in_degree(p["id"]) for p in attendus))

    def test_recherche(self):
        articles = rechercher(self.articles, "les articles les plus cités en IA depuis 2022", self.tables)
        self.assertTrue(articles)
        self.assertTrue(all(a["annee"] >= 2022 for a in articles))
        self.assertTrue(any(a["thematique_id"] == "T001" for a in articles))
        scores = [self.cites.in_degree(p["id"]) for p in articles]
        self.assertEqual(scores, sorted(scores, reverse=True))
        autres = rechercher(self.articles, "3tini top 3 articles f IA f 2025", self.tables)
        self.assertEqual(len(autres), 3)
        self.assertEqual([p["annee"] for p in autres], [2025]*3)
        self.assertFalse(rechercher(self.articles, "XYZinconnu", self.tables))

    def test_personnalisation(self):
        p = self.tables["publications"]["P0001"]
        self.assertTrue(bref(p, True))
        self.assertTrue(bref(p))
        proches = similaires(p, self.articles)
        self.assertTrue(proches)
        self.assertTrue(all(t["id"] != p["id"] for _,t,_ in proches))
        recos = proposer(self.tables, [p["thematique_id"]], [p["id"]], [])
        self.assertTrue(recos)
        self.assertTrue(all(t["id"] != p["id"] and t["thematique_id"] == p["thematique_id"] for _,t,_ in recos))

    def test_assistant(self):
        self.assertEqual(repondre("Kifach nswel 3la PDF dyali ?", self.tables).page, "lecturepdf")
        self.assertEqual(repondre("Où se trouve le graphe 3D ?", self.tables).page, "exploration")
        self.assertFalse(repondre("Quel temps fait-il à Paris ?", self.tables).page)


class TestDocuments(unittest.TestCase):
    def test_lecture_en_session(self):
        from streamlit.testing.v1 import AppTest
        chemin_page = str(DATA.parent / "pages" / "9_Lecture.py")
        interface = AppTest.from_file(chemin_page, default_timeout=15).run()
        fichier = BytesIO()
        dessin = Canvas(fichier)
        for texte in ("Objectif du projet.", "Le budget est de 4500 dirhams."):
            dessin.drawString(42, 750, texte)
            dessin.showPage()
        dessin.save()
        interface.file_uploader[0].upload("essai.pdf", fichier.getvalue(), "application/pdf").run()
        self.assertFalse(interface.exception)
        interface.chat_input[0].set_value("Ch7al budget ?").run()
        self.assertIn("p. 2 · Le budget est de 4500 dirhams.", interface.session_state["pdf_actif"]["journal"][-1][1])
        interface.chat_input[0].set_value("Quel est le climat de Tokyo ?").run()
        self.assertIn("pas trouvé", interface.session_state["pdf_actif"]["journal"][-1][1])
        interface.file_uploader[0].clear().run()
        self.assertNotIn("pdf_actif", interface.session_state)
        self.assertFalse(interface.exception)

    def test_pdf_prive(self):
        buf = BytesIO()
        dessin = Canvas(buf)
        for phrase in ("Objectif de notre essai.", "Le budget est de 4500 dirhams."):
            dessin.drawString(50, 600, phrase)
            dessin.showPage()
        dessin.save()
        pages = extraire_pdf(buf.getvalue())
        self.assertEqual(passages(pages,"Ch7al budget ?"), [(2,"Le budget est de 4500 dirhams.")])
        self.assertEqual(passages(pages, "Quelle est la capitale du Japon ?"), [])
        with self.assertRaises(ValueError):
            extraire_pdf(b"document corrompu")

    def test_exports(self):
        lignes = [{"Titre": "=1+1", "Année": 2024}, {"Titre": "Exemple A & B", "Année": 2025}]
        feuille = load_workbook(BytesIO(excel(lignes))).active
        self.assertEqual(feuille["A2"].data_type, "s")
        self.assertEqual(feuille["B3"].value, 2025)
        self.assertIn("Exemple A & B", extraire_pdf(pdf(lignes, "Sélection"))[0])
        texte, bib = citation("Titre", ["A. Ali", "N. Diop"], 2025, "Revue", identifiant="P13")
        self.assertNotIn("doi.org", texte)
        self.assertIn("author = {A. Ali and N. Diop}", bib)
