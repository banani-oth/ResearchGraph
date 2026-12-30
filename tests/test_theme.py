"""Tests unitaires pour la personnalisation des thèmes."""

import re
import unittest

from services.theme import (
    CLES_COULEURS,
    POLICES,
    PRESETS,
    THEME_DEFAUT_CLAIR,
    THEME_DEFAUT_SOMBRE,
    generer_css_theme,
    normaliser_theme,
    valider_couleur,
)


class TestTheme(unittest.TestCase):
    def test_presets_valides(self):
        self.assertGreaterEqual(len(PRESETS), 10)
        modes = {cfg["mode"] for cfg in PRESETS.values()}
        self.assertEqual(modes, {"clair", "sombre"})
        for nom, cfg in PRESETS.items():
            for cle in CLES_COULEURS:
                self.assertIn(cle, cfg, f"Clé {cle} manquante dans {nom}")
                self.assertRegex(cfg[cle], re.compile(r"^#[0-9a-fA-F]{6}$"))
            self.assertIn(cfg["police"], POLICES)

    def test_valider_couleur_securite(self):
        self.assertEqual(valider_couleur("#Ab12Cd", "#000000"), "#ab12cd")
        self.assertEqual(valider_couleur("red; background:url(x)", "#123456"), "#123456")
        self.assertEqual(valider_couleur(None, "#abcdef"), "#abcdef")

    def test_normaliser_theme_fallback(self):
        clair = normaliser_theme(None, sombre_fallback=False)
        sombre = normaliser_theme(None, sombre_fallback=True)
        self.assertEqual(clair["mode"], "clair")
        self.assertEqual(clair["rg"], THEME_DEFAUT_CLAIR["rg"])
        self.assertEqual(sombre["mode"], "sombre")
        self.assertEqual(sombre["rg"], THEME_DEFAUT_SOMBRE["rg"])

    def test_normaliser_theme_bornes(self):
        cfg = normaliser_theme(
            {
                "mode": "clair",
                "rg": "invalide",
                "radius": 999,
                "police": "Inconnue",
                "bleu_action": "#ff5500",
            }
        )
        self.assertEqual(cfg["rg"], THEME_DEFAUT_CLAIR["rg"])
        self.assertEqual(cfg["bleu_action"], "#ff5500")
        self.assertEqual(cfg["radius"], 28)
        self.assertEqual(cfg["police"], "DM Sans")

    def test_generer_css_theme(self):
        css_clair = generer_css_theme(PRESETS["Indigo"])
        self.assertIn("<style>", css_clair)
        self.assertIn("--rg:#4f46e5!important;", css_clair)
        self.assertIn("--bleu-action:#4338ca!important;", css_clair)

        css_sombre = generer_css_theme(PRESETS["Sombre Néon Cyber"])
        self.assertIn("--rg:#f472b6!important;", css_sombre)
        self.assertIn('body [data-testid="stMainBlockContainer"]', css_sombre)


if __name__ == "__main__":
    unittest.main()
