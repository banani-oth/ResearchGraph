from unittest import TestCase

from services.lecture import extraire_pdf
from services.libre_acces import avec_mots, document, index_ouvert, rechercher_ouverts


class TestOuvert(TestCase):
    def test_integrite_des_editions(self):
        articles = index_ouvert()
        self.assertEqual(len(articles), 21)
        self.assertEqual(len({p["doi"] for p in articles.values()}), len(articles))
        for ident, p in articles.items():
            with self.subTest(article=ident):
                self.assertTrue(p["auteurs"] and p["titre"] and p["mots_cles"])
                self.assertTrue(p["source"].startswith("https://"))
                self.assertTrue(p["licence"].endswith("by/4.0/"))
                self.assertEqual(len(extraire_pdf(document(ident))), p["nb_pages"])

    def test_limites_du_catalogue(self):
        for ident in ("P0046", "OA-../.env", "OA-absent"):
            with self.assertRaises(KeyError):
                document(ident)

    def test_combinaisons(self):
        tags = ["Graphes", "Visualisation"]
        self.assertEqual(len(rechercher_ouverts(selection=tags)), 2)
        self.assertEqual(len(rechercher_ouverts(selection=tags, tous=False)), 5)
        self.assertTrue(avec_mots(["Éducation", "Santé"], ["education"], True))
        self.assertFalse(avec_mots(["Éducation"], ["education", "sante"], True))
        self.assertFalse(avec_mots(["BERT"], ["BE"], False))

    def test_recherche(self):
        for terme in ("10.21105/joss.05372", "Brodersen", "netgraph"):
            self.assertEqual(rechercher_ouverts(terme)[0]["id"], "OA-05372")
        self.assertEqual(len(rechercher_ouverts("BERT")), 3)
        self.assertEqual(len(rechercher_ouverts("IA sante")), 1)
        self.assertEqual(len(rechercher_ouverts("graphe", ["Python"], annee=2023, editeur="JOSS")), 2)
        self.assertEqual(rechercher_ouverts("introuvable"), [])
