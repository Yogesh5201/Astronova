"""Unit tests for CalculationConfig (offline; no Swiss Ephemeris)."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from astrova_ephemeris.config import CalculationConfig, ephe_path_from_env
from astrova_ephemeris.errors import ConfigurationError


class TestCalculationConfig(unittest.TestCase):
    def test_defaults_are_astrova_conventions(self):
        c = CalculationConfig()
        self.assertEqual(c.zodiac, "sidereal")
        self.assertEqual(c.ayanamsha, "lahiri")
        self.assertEqual(c.node_type, "mean")
        self.assertEqual(c.house_system, "whole_sign")
        self.assertEqual(c.ephemeris_mode, "swieph")

    def test_house_system_code_mapping(self):
        self.assertEqual(CalculationConfig().house_system_code, "W")
        self.assertEqual(CalculationConfig(house_system="placidus").house_system_code, "P")
        self.assertEqual(CalculationConfig(house_system="equal").house_system_code, "E")

    def test_to_dict_roundtrip_keys(self):
        d = CalculationConfig().to_dict()
        self.assertEqual(
            set(d),
            {"zodiac", "ayanamsha", "node_type", "house_system", "ephemeris_mode"},
        )

    def test_frozen_snapshot_is_immutable(self):
        c = CalculationConfig()
        with self.assertRaises(Exception):
            c.ayanamsha = "raman"  # type: ignore[misc]

    def test_rejects_tropical_zodiac(self):
        with self.assertRaises(ConfigurationError):
            CalculationConfig(zodiac="tropical")

    def test_rejects_unknown_ayanamsha(self):
        with self.assertRaises(ConfigurationError):
            CalculationConfig(ayanamsha="not_a_real_ayanamsha")

    def test_rejects_unknown_house_system(self):
        with self.assertRaises(ConfigurationError):
            CalculationConfig(house_system="vehlow")

    def test_rejects_unknown_node_type(self):
        with self.assertRaises(ConfigurationError):
            CalculationConfig(node_type="osculating")

    def test_rejects_unknown_ephemeris_mode(self):
        with self.assertRaises(ConfigurationError):
            CalculationConfig(ephemeris_mode="jpl_horizons")

    def test_from_env_reads_overrides(self):
        keys = ["ASTROVA_AYANAMSHA", "ASTROVA_NODE_TYPE",
                "ASTROVA_HOUSE_SYSTEM", "ASTROVA_EPHEMERIS_MODE", "ASTROVA_EPHE_PATH"]
        saved = {k: os.environ.get(k) for k in keys}
        try:
            os.environ["ASTROVA_AYANAMSHA"] = "Raman"       # case-insensitive
            os.environ["ASTROVA_NODE_TYPE"] = "true"
            os.environ["ASTROVA_HOUSE_SYSTEM"] = "placidus"
            os.environ["ASTROVA_EPHEMERIS_MODE"] = "moshier"
            os.environ["ASTROVA_EPHE_PATH"] = "/data/ephe"
            c = CalculationConfig.from_env()
            self.assertEqual(c.ayanamsha, "raman")
            self.assertEqual(c.node_type, "true")
            self.assertEqual(c.house_system, "placidus")
            self.assertEqual(c.ephemeris_mode, "moshier")
            self.assertEqual(ephe_path_from_env(), "/data/ephe")
        finally:
            for k, v in saved.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v


if __name__ == "__main__":
    unittest.main()
