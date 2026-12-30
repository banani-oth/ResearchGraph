import unittest
from unittest.mock import Mock

from pymongo.errors import DuplicateKeyError

from services.fil import publier, commenter, vignette, modifier, supprimer


class TestFil(unittest.TestCase):
    def setUp(self):
        self.db = Mock()
        self.db.articles_fil.find_one.return_value = None
        self.meta = (self.db, "Mon article", "Auteur", "T001", "Résumé")

    def test_article_texte(self):
        identifiant = publier(*self.meta, texte="Un article sans pièce jointe.")
        article = self.db.articles_fil.insert_one.call_args.args[0]
        self.assertEqual(article["_id"], identifiant)
        self.assertFalse(article["avec_pdf"])
        self.assertEqual(article["texte"], "Un article sans pièce jointe.")
        self.db.publications.insert_one.assert_not_called()

    def test_fichiers_invalides(self):
        for fichier in [None, b"document", b"%PDF-1.4", b"%PDF-" + b"x"*10485760 + b"%%EOF"]:
            with self.assertRaises(ValueError):
                publier(*self.meta, pdf=fichier)
        with self.assertRaises(ValueError):
            vignette(b"pas une image")
        self.db.articles_fil.insert_one.assert_not_called()

    def test_doublon(self):
        self.db.articles_fil.insert_one.side_effect = DuplicateKeyError("doublon")
        with self.assertRaisesRegex(ValueError, "déjà"):
            publier(*self.meta, texte="Même article")

    def test_commentaire_vide(self):
        with self.assertRaises(ValueError):
            commenter(self.db, "P0001", "Auteur", "   ")
        self.db.commentaires_fil.insert_one.assert_not_called()

    def test_correction_conserve_fichiers_et_identifiant(self):
        pdf = b"%PDF-1.4\n%%EOF"
        self.db.articles_fil.find_one.side_effect = [{"pdf": pdf, "couverture": b"img"}, None]
        modifier(self.db, "F1", 2, "Titre corrigé", "Auteur", "T001", "Résumé", compte_id="a")
        filtre, actions = self.db.articles_fil.update_one.call_args.args
        self.assertEqual(filtre, {"_id": "F1", "compte_id": "a", "version": 2})
        self.assertNotIn("_id", actions["$set"])
        self.assertEqual(actions["$set"]["pdf"], pdf)
        self.assertEqual(actions["$set"]["couverture"], b"img")
        self.assertEqual(actions["$inc"], {"version": 1})

    def test_aucune_modification_sans_autorisation(self):
        with self.assertRaises(ValueError):
            modifier(self.db, "F1", 1, "T", "A", "T001", "R", "Texte", compte_id="intrus")
        self.db.articles_fil.update_one.assert_not_called()
        with self.assertRaises(ValueError):
            supprimer(self.db, "P0001", "a", 1)
        self.db.articles_fil.delete_one.assert_not_called()

    def test_suppression_refusee_ou_perimee(self):
        self.db.articles_fil.delete_one.return_value.deleted_count = 0
        with self.assertRaises(ValueError):
            supprimer(self.db, "F1", "autre", 1)
        self.db.commentaires_fil.delete_many.assert_not_called()
        self.db.utilisateurs.update_many.assert_not_called()

    def test_suppression_et_nettoyage(self):
        self.db.articles_fil.delete_one.return_value.deleted_count = 1
        supprimer(self.db, "F1", "a", 1)
        self.db.articles_fil.delete_one.assert_called_once_with({"_id": "F1", "compte_id": "a", "version": 1})
        self.db.commentaires_fil.delete_many.assert_called_once_with({"article": "F1"})
        self.db.reactions.delete_one.assert_called_once_with({"_id": "F1"})
        self.assertEqual(self.db.utilisateurs.update_many.call_count, 2)
