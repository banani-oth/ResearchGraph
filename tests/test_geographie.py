import unittest

from services.geographie import bilan_geographique


class TestGeographie(unittest.TestCase):
    tables = {
        "institutions": {"i1": {"pays": "Maroc"}, "i2": {"pays": "France"}, "i3": {"pays": "Canada"}},
        "chercheurs": {
            "a": {"institution_id": "i1"}, "b": {"institution_id": "i1"},
            "c": {"institution_id": "i2"}, "d": {"institution_id": "i3"},
        },
    }

    def test_plusieurs_auteurs_du_meme_pays(self):
        articles = [
            {"id": "p1", "auteurs": [{"id": i} for i in "abcd"]},
            {"id": "p2", "auteurs": [{"id": i} for i in "ab"]},
        ]
        pays, paires, internationaux, incomplets = bilan_geographique(articles, self.tables)
        self.assertEqual(pays["Maroc"], {"publications": 2, "chercheurs": 2})
        self.assertEqual(len(paires), 3)
        self.assertEqual(paires[("France", "Maroc")], ["p1"])
        self.assertEqual((internationaux, incomplets), (1, 0))

    def test_affiliation_inconnue(self):
        article = {"id": "p3", "auteurs": [{"id": "a"}, {"id": "inconnu"}]}
        pays, paires, internationaux, incomplets = bilan_geographique([article], self.tables)
        self.assertEqual(list(pays), ["Maroc"])
        self.assertEqual((paires, internationaux, incomplets), ({}, 0, 1))

    def test_selection_vide(self):
        self.assertEqual(bilan_geographique([], self.tables), ({}, {}, 0, 0))

    def test_villes_et_collaborations_nationales(self):
        tables = dict(self.tables, institutions={
            "i1": {"pays": "Maroc", "ville": "Rabat"},
            "i2": {"pays": "Maroc", "ville": "Fès"},
            "i3": {"pays": "Canada", "ville": "Montréal"},
        })
        articles = [{"id": "a", "auteurs": [{"id": i} for i in "abc"]},
                    {"id": "b", "auteurs": [{"id": i} for i in "acd"]}]
        villes, liens, internationaux, inconnus = bilan_geographique(articles, tables, "ville")
        self.assertEqual(villes["Rabat", "Maroc"], {"publications": 2, "chercheurs": 2})
        self.assertEqual(liens[("Fès", "Maroc"), ("Rabat", "Maroc")], ["a", "b"])
        self.assertEqual((internationaux, inconnus), (1, 0))
