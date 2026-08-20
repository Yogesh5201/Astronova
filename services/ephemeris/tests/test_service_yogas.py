"""
Integration tests for service.yogas — the opt-in yoga/dosha pattern detector.
Offline: builds complete StructuredCharts with the test builders (no Swiss
Ephemeris) and checks the wiring, per-detector results, the honest
"present: None" guards for absent grahas, hard-fails, summary, node toggle, and
JSON-serializability.
"""
from __future__ import annotations

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.dirname(__file__))  # for _builders when run directly

from astrova_ephemeris import service
from astrova_ephemeris import yogas as y
from astrova_ephemeris.config import CalculationConfig
from astrova_ephemeris.contract import StructuredChart
from _builders import make_planet, make_angle, make_houses, make_meta

_DISPLAY = {"sun": "Sun", "moon": "Moon", "mars": "Mars", "mercury": "Mercury",
            "jupiter": "Jupiter", "venus": "Venus", "saturn": "Saturn",
            "rahu": "Rahu", "ketu": "Ketu"}

_BIRTH = {"year": 1990, "month": 1, "day": 1, "hour": 12, "minute": 0,
          "second": 0, "latitude": 28.6, "longitude": 77.2,
          "iana_timezone": "Asia/Kolkata", "time_accuracy": "exact",
          "place_label": None, "fold": 0}


def make_full_chart(asc_lon, planet_specs, *, birth=None):
    config = CalculationConfig()
    planets = [make_planet(bid, _DISPLAY[bid], lon, asc_lon=asc_lon)
               for bid, lon in planet_specs.items()]
    return StructuredChart(
        birth=_BIRTH if birth is None else birth,
        meta=make_meta(config),
        ascendant=make_angle(asc_lon), midheaven=make_angle(10.0),
        planets=planets, houses=make_houses(asc_lon),
    )


# Ascendant Aries(0). A deliberately yoga-rich chart:
#  mars   Capricorn 280 (exalted, 10th from Lagna)  -> Ruchaka
#  jupiter Cancer   100 (exalted, 4th from Lagna & Moon) -> Hamsa + Gaja-Kesari
#  sun+mercury Aquarius 310/315 (same sign)        -> Budha-Aditya
#  venus  Taurus     35 (2nd from Aries Moon)       -> Sunapha
#  moon   Aries       5
RICH = make_full_chart(0.0, {
    "sun": 310.0, "moon": 5.0, "mars": 280.0, "mercury": 315.0,
    "jupiter": 100.0, "venus": 35.0, "saturn": 311.0,
    "rahu": 200.0, "ketu": 20.0,
})


class TestYogaServiceShape(unittest.TestCase):
    def setUp(self):
        self.r = service.yogas(RICH)

    def test_top_level_keys(self):
        for k in ("conventions", "positions", "yogas", "doshas", "summary",
                  "missing", "deferred"):
            self.assertIn(k, self.r)

    def test_positions_include_ascendant_and_planets(self):
        self.assertEqual(self.r["positions"]["ascendant"]["house"], 1)
        self.assertEqual(self.r["positions"]["sun"]["sign"], 11)   # Aquarius = 11
        self.assertIn("moon", self.r["positions"])

    def test_conventions_identity(self):
        self.assertEqual(self.r["conventions"]["system"],
                         "parashari_yoga_dosha_detection")

    def test_json_serializable(self):
        json.dumps(self.r)

    def test_does_not_mutate_chart(self):
        before = RICH.to_dict()
        service.yogas(RICH)
        self.assertEqual(RICH.to_dict(), before)


class TestYogaDetections(unittest.TestCase):
    def setUp(self):
        self.r = service.yogas(RICH)

    def test_mahapurusha_ruchaka_and_hamsa(self):
        present = self.r["yogas"]["pancha_mahapurusha"]["present"]
        self.assertIn("Ruchaka", present)
        self.assertIn("Hamsa", present)

    def test_gaja_kesari_present(self):
        self.assertTrue(self.r["yogas"]["gaja_kesari"]["present"])

    def test_budha_aditya_present(self):
        self.assertTrue(self.r["yogas"]["budha_aditya"]["present"])

    def test_sunapha_present(self):
        self.assertTrue(self.r["yogas"]["sunapha"]["present"])

    def test_summary_lists_present_yogas(self):
        yp = self.r["summary"]["yogas_present"]
        self.assertIn("Ruchaka", yp)
        self.assertIn("Gaja-Kesari", yp)
        self.assertIn("Budha-Aditya", yp)

    def test_mangal_reports_all_three_references(self):
        per = self.r["doshas"]["mangal"]["per_reference"]
        self.assertEqual(set(per), {"lagna", "moon", "venus"})

    def test_no_missing_in_complete_chart(self):
        self.assertEqual(self.r["missing"], [])

    def test_deferred_echoed(self):
        names = {d["name"] for d in self.r["deferred"]}
        self.assertIn("Raja yogas", names)


class TestKaalSarpAndParivartana(unittest.TestCase):
    def test_kaal_sarp_present_when_hemmed(self):
        chart = make_full_chart(0.0, {
            "rahu": 0.0, "ketu": 180.0,
            "sun": 30.0, "moon": 60.0, "mars": 90.0, "mercury": 45.0,
            "jupiter": 120.0, "venus": 100.0, "saturn": 150.0,
        })
        res = service.yogas(chart)
        self.assertTrue(res["doshas"]["kaal_sarp"]["present"])
        self.assertIn("Kaal-Sarp", res["summary"]["doshas_present"])

    def test_kaal_sarp_not_determinable_without_nodes(self):
        chart = make_full_chart(0.0, {
            "sun": 30.0, "moon": 60.0, "mars": 90.0, "mercury": 45.0,
            "jupiter": 120.0, "venus": 100.0, "saturn": 150.0,
        })
        res = service.yogas(chart)
        self.assertFalse(res["doshas"]["kaal_sarp"]["determinable"])
        self.assertIsNone(res["doshas"]["kaal_sarp"]["present"])

    def test_parivartana_detected(self):
        # Sun in Aries (lord Mars), Mars in Leo (lord Sun).
        chart = make_full_chart(0.0, {
            "sun": 5.0, "mars": 130.0, "moon": 200.0,
        })
        res = service.yogas(chart)
        pairs = res["yogas"]["parivartana"]
        self.assertEqual(len(pairs), 1)
        self.assertEqual(pairs[0]["planets"], ["mars", "sun"])
        self.assertIn("Parivartana", res["summary"]["yogas_present"])


class TestGuardsAndToggles(unittest.TestCase):
    def test_absent_graha_yoga_is_none_not_false(self):
        # No Jupiter -> Gaja-Kesari must be {"present": None, ...}, never False.
        chart = make_full_chart(0.0, {"sun": 10.0, "moon": 40.0, "mars": 70.0})
        res = service.yogas(chart)
        self.assertIsNone(res["yogas"]["gaja_kesari"]["present"])
        self.assertIn("requires", res["yogas"]["gaja_kesari"]["reason"])

    def test_missing_grahas_listed(self):
        chart = make_full_chart(0.0, {"sun": 10.0, "moon": 40.0, "mars": 70.0})
        res = service.yogas(chart)
        self.assertEqual(set(res["missing"]),
                         {"mercury", "jupiter", "venus", "saturn"})

    def test_no_moon_hard_fails(self):
        chart = make_full_chart(0.0, {"sun": 10.0, "mars": 70.0})
        with self.assertRaises(ValueError) as ctx:
            service.yogas(chart)
        self.assertIn("Moon", str(ctx.exception))

    def test_missing_house_hard_fails(self):
        # A Mahapurusha graha with house=None must hard-fail, not guess.
        config = CalculationConfig()
        planets = [
            make_planet("moon", "Moon", 40.0, asc_lon=0.0),
            make_planet("mars", "Mars", 280.0, asc_lon=None),   # house=None
        ]
        chart = StructuredChart(
            birth=_BIRTH, meta=make_meta(config),
            ascendant=make_angle(0.0), midheaven=make_angle(10.0),
            planets=planets, houses=make_houses(0.0),
        )
        with self.assertRaises(ValueError) as ctx:
            service.yogas(chart)
        self.assertIn("house", str(ctx.exception).lower())

    def test_mangal_second_house_toggle(self):
        # Mars in the 2nd from Lagna: manglik only when the 2nd is included.
        # Asc Aries(0), Mars Taurus(35 -> sign1 -> 2nd house).
        chart = make_full_chart(0.0, {"moon": 200.0, "mars": 35.0})
        with_2 = service.yogas(chart, mangal_include_second=True)
        without_2 = service.yogas(chart, mangal_include_second=False)
        self.assertTrue(with_2["doshas"]["mangal"]["per_reference"]["lagna"]["manglik"])
        self.assertFalse(without_2["doshas"]["mangal"]["per_reference"]["lagna"]["manglik"])

    def test_node_toggle_moon_yoga(self):
        # Rahu in the 2nd from Moon: Sunapha only when nodes are included.
        # Moon Aries(0), Rahu Taurus(35 -> 2nd).
        chart = make_full_chart(0.0, {"moon": 5.0, "rahu": 35.0, "ketu": 215.0,
                                      "sun": 200.0})
        off = service.yogas(chart)
        on = service.yogas(chart, include_nodes_in_moon_yogas=True)
        self.assertFalse(off["yogas"]["sunapha"]["present"])
        self.assertTrue(on["yogas"]["sunapha"]["present"])


if __name__ == "__main__":
    unittest.main()
