import unittest

from services.fil import RUBRIQUES, correspond, preparer_depot


class TestDepot(unittest.TestCase):
    def setUp(self):
        self.d = dict(titre=" Étude des réseaux ", auteurs="Salma Amrani", theme="T001",
                      resume="Nos hypothèses.", texte="Texte complet", structure=False,
                      meta={"type": "Manuscrit", "Objectif": "ancienne valeur",
                            "doi": "https://doi.org/10.1234/essai"})

    def test_apercu_sans_mutation(self):
        doc = preparer_depot(self.d)
        self.assertNotIn("Objectif", doc["meta"])
        self.assertEqual(doc["meta"]["doi"], "10.1234/essai")
        self.assertEqual(doc["titre"], "Étude des réseaux")
        self.assertIn("Objectif", self.d["meta"])

    def test_revue_requise(self):
        self.d["meta"]["type"] = "Article publié en revue"
        with self.assertRaisesRegex(ValueError, "revue"):
            preparer_depot(self.d)
        self.d["meta"]["revue"] = "Revue A"
        self.assertEqual(preparer_depot(self.d)["meta"]["revue"], "Revue A")

    def test_structure(self):
        self.d["structure"] = True
        with self.assertRaisesRegex(ValueError, "quatre"):
            preparer_depot(self.d)
        self.d["meta"].update({r: "valeur" for r in RUBRIQUES})
        self.assertIn("Résultats — valeur", preparer_depot(self.d)["resume"])

    def test_recherche_multichamp(self):
        article = preparer_depot(self.d)
        themes = {"T001": "Intelligence artificielle"}
        for q in ["reseaux salma", "hypotheses", "10.1234/essai", "ARTIFICIELLE"]:
            self.assertTrue(correspond(article, q, themes))
        self.assertFalse(correspond(article, "reseaux médecine", themes))

    def test_document_requis(self):
        self.d["texte"] = " "
        with self.assertRaisesRegex(ValueError, "PDF"):
            preparer_depot(self.d)
