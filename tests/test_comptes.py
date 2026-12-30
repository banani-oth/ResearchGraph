import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import Mock

from pymongo.errors import DuplicateKeyError

from services.comptes import ErreurCompte, connecter, inscrire, modifier_favori


class TestComptes(unittest.TestCase):
    def setUp(self):
        self.base = Mock()
        self.users = self.base.utilisateurs
        self.users.insert_one.return_value.inserted_id = 42
        self.users.update_one.return_value.modified_count = 0
        self.secret = "Phrase de test locale"
        self.inscription = (self.base, "  Amal  Test  ", " Amal@Example.org ", self.secret, self.secret)

    def test_connexion(self):
        p = inscrire(*self.inscription)
        self.assertEqual(p["email"], "amal@example.org")
        self.assertEqual(p["nom"], "Amal Test")
        doc = self.users.insert_one.call_args.args[0]
        self.assertNotIn(self.secret, repr(doc))
        self.assertNotIn("empreinte", p)
        self.users.find_one.return_value = {**doc, "_id": 42}
        self.assertEqual(connecter(self.base, "AMAL@example.org", self.secret), p)
        with self.assertRaisesRegex(ErreurCompte, "identifiants"):
            connecter(self.base, p["email"], "mot de passe incorrect")
        self.users.find_one.return_value = None
        with self.assertRaisesRegex(ErreurCompte, "identifiants"):
            connecter(self.base, p["email"], self.secret)

    def test_validation(self):
        for champ, valeur in [(1, "  "), (2, "erreur"), (3, "trop court"), (4, "different")]:
            args = list(self.inscription)
            args[champ] = valeur
            with self.assertRaises(ErreurCompte):
                inscrire(*args)
        self.users.insert_one.assert_not_called()
        self.users.insert_one.side_effect = DuplicateKeyError("doublon")
        with self.assertRaisesRegex(ErreurCompte, "existe"):
            inscrire(*self.inscription)

    def test_favoris_prives(self):
        modifier_favori(self.base, 42, "P0021", True)
        self.users.update_one.assert_called_once_with({"_id": 42}, {"$addToSet": {"favoris": "P0021"}})
        modifier_favori(self.base, 42, "P0021", False)
        self.users.update_one.assert_called_with({"_id": 42}, {"$pull": {"favoris": "P0021"}})

    def test_attente_apres_echecs(self):
        self.users.find_one.return_value = {"bloque_jusqua": datetime.now(timezone.utc) + timedelta(minutes=5)}
        with self.assertRaisesRegex(ErreurCompte, "attente"):
            connecter(self.base, "amal@example.org", self.secret)
        self.users.update_one.assert_not_called()
