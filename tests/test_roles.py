import unittest
from unittest.mock import Mock

from services.comptes import inscrire
from services.fil import supprimer_admin
from services.roles import (
    changer_role,
    normaliser_role,
    peut_gerer_roles,
    peut_moderer,
    peut_modifier_article,
    peut_publier,
    peut_supprimer_article,
)


class TestRoles(unittest.TestCase):
    def test_permissions(self):
        self.assertTrue(peut_publier("admin"))
        self.assertTrue(peut_publier("chercheur"))
        self.assertFalse(peut_publier("etudiant"))
        self.assertTrue(peut_gerer_roles("admin"))
        self.assertFalse(peut_gerer_roles("chercheur"))
        self.assertFalse(peut_gerer_roles("etudiant"))
        self.assertTrue(peut_moderer("admin"))
        self.assertFalse(peut_moderer("chercheur"))
        self.assertEqual(normaliser_role("inconnu"), "chercheur")

    def test_propriete_et_moderation(self):
        propre = {"date": "2026", "compte_id": "u1"}
        autre = {"date": "2026", "compte_id": "u2"}
        ext = {"date": "2026", "compte_id": None, "externe": True}

        self.assertTrue(peut_modifier_article("chercheur", "u1", propre))
        self.assertFalse(peut_modifier_article("chercheur", "u1", autre))
        self.assertFalse(peut_modifier_article("etudiant", "u1", propre))
        self.assertTrue(peut_modifier_article("admin", "u1", autre))
        self.assertFalse(peut_modifier_article("admin", "u1", ext))

        self.assertTrue(peut_supprimer_article("admin", "u1", autre))
        self.assertTrue(peut_supprimer_article("admin", "u1", ext))
        self.assertFalse(peut_supprimer_article("chercheur", "u1", autre))

    def test_inscription_bloque_admin(self):
        base = Mock()
        base.utilisateurs.insert_one.return_value.inserted_id = 1
        secret = "Phrase securisee test"
        p = inscrire(base, "Nadia Test", "nadia@example.org", secret, secret, role="admin")
        self.assertEqual(p["role"], "chercheur")
        p2 = inscrire(base, "Ali Test", "ali@example.org", secret, secret, role="etudiant")
        self.assertEqual(p2["role"], "etudiant")

    def test_changer_role_et_suppression_admin(self):
        base = Mock()
        base.utilisateurs.count_documents.return_value = 1
        base.utilisateurs.update_one.return_value.matched_count = 1
        with self.assertRaises(PermissionError):
            changer_role(base, "chercheur", "u1", "u2", "admin")
        with self.assertRaises(ValueError):
            changer_role(base, "admin", "u1", "u1", "chercheur")
        self.assertEqual(changer_role(base, "admin", "u1", "u2", "etudiant"), "etudiant")

        with self.assertRaises(PermissionError):
            supprimer_admin(base, "F123", "chercheur")
        base.articles_fil.delete_one.return_value.deleted_count = 1
        supprimer_admin(base, "F123", "admin")
        base.articles_fil.delete_one.assert_called_once_with({"_id": "F123"})
