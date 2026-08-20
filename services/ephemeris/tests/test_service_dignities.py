"""
Tests for planetary dignities & relationships WIRED INTO the service layer (offline).

Like test_service_aspects.py, these need NO Swiss Ephemeris: they build a valid
StructuredChart with `_builders` (positions placed by real vedic_math), then
exercise `service.planetary_dignities` and its serialization — pinning the
integration point: chart positions -> dignities/relationships -> JSON. The nodes
present in the builder chart (Rahu/Ketu) must be EXCLUDED, never fabricated.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

import _builders as b
from astrova_ephemeris import service


class TestServiceDignities(unittest.TestCase):
    def setUp(self):
        # asc=100 (Cancer), sun=280 (Cap), moon=45 (Tau), mars=120 (Leo),
        # jupiter=200 (Lib), saturn=300 (Aqu 0deg), rahu=50 (Tau), ketu=230 (Sco).
        self.chart = b.build_valid_chart()
        self.out = service.planetary_dignities(self.chart)

    def test_only_classical_grahas_have_dignities(self):
        dig = self.out["dignities"]
        self.assertEqual(set(dig), {"sun", "moon", "mars", "jupiter", "saturn"})
        self.assertNotIn("rahu", dig)
        self.assertNotIn("ketu", dig)
        self.assertNotIn("ascendant", dig)

    def test_specific_dignities(self):
        dig = self.out["dignities"]
        self.assertEqual(dig["moon"]["dignity"], "exalted")          # Taurus
        self.assertEqual(dig["saturn"]["dignity"], "moolatrikona")   # Aquarius 0deg
        self.assertEqual(dig["sun"]["dignity"], "inimical_sign")     # Capricorn (Saturn's)
        self.assertEqual(dig["mars"]["dignity"], "friendly_sign")    # Leo (Sun's)
        self.assertEqual(dig["jupiter"]["dignity"], "inimical_sign") # Libra (Venus's)

    def test_dignity_reports_sign_numbers(self):
        self.assertEqual(self.out["dignities"]["moon"]["sign"], 2)     # Taurus
        self.assertEqual(self.out["dignities"]["saturn"]["sign"], 11)  # Aquarius

    def test_nodes_excluded_with_reason(self):
        self.assertEqual(self.out["excluded"]["bodies"], ["ketu", "rahu"])
        self.assertIn("disputed", self.out["excluded"]["reason"])

    def test_compound_matrix_is_ordered_pairs_of_present_grahas(self):
        comp = self.out["compound_relationships"]
        # 5 classical grahas present -> 5*4 = 20 directed pairs.
        self.assertEqual(len(comp), 20)
        keys = {(r["planet"], r["other"]) for r in comp}
        self.assertIn(("mars", "saturn"), keys)
        self.assertNotIn(("rahu", "sun"), keys)     # nodes never appear

    def test_compound_specific_relations(self):
        comp = {(r["planet"], r["other"]): r for r in self.out["compound_relationships"]}
        # Mars(Leo) & Saturn(Aqu): natural neutral, temporal enemy -> enemy.
        self.assertEqual(comp[("mars", "saturn")]["natural"], "neutral")
        self.assertEqual(comp[("mars", "saturn")]["temporal"], "enemy")
        self.assertEqual(comp[("mars", "saturn")]["relation"], "enemy")
        # Reverse is asymmetric via natural: Saturn->Mars enemy + enemy -> great_enemy.
        self.assertEqual(comp[("saturn", "mars")]["natural"], "enemy")
        self.assertEqual(comp[("saturn", "mars")]["relation"], "great_enemy")
        # Sun(Cap) & Moon(Tau): natural friend, temporal enemy -> neutral.
        self.assertEqual(comp[("sun", "moon")]["relation"], "neutral")

    def test_conventions_included_with_caveats(self):
        c = self.out["conventions"]
        self.assertEqual(c["nodes"]["convention"], "out_of_scope")
        self.assertIn("undisputed", c["verification"])

    def test_output_is_json_serializable(self):
        self.assertTrue(json.dumps(self.out))

    def test_no_chart_mutation(self):
        before = service.chart_to_json(self.chart)
        service.planetary_dignities(self.chart)
        self.assertEqual(before, service.chart_to_json(self.chart))


if __name__ == "__main__":
    unittest.main(verbosity=2)
