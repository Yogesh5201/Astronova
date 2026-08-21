import unittest
from astrova_ephemeris.compatibility import (
    calculate_ashtakoota,
    varna_koota,
    get_vashya,
    yoni_koota
)

class TestCompatibility(unittest.TestCase):
    def test_varna(self):
        # Cancer (4, Brahmin) vs Aries (1, Kshatriya)
        # Boy Cancer (Brahmin, 4) >= Girl Aries (Kshatriya, 3) -> 1
        self.assertEqual(varna_koota(4, 1)["score"], 1.0)
        # Boy Aries (3) >= Girl Cancer (4) -> 0
        self.assertEqual(varna_koota(1, 4)["score"], 0.0)

    def test_vashya_assignment(self):
        self.assertEqual(get_vashya(1, 10.0), "chatushpada")
        self.assertEqual(get_vashya(5, 5.0), "vanachara")
        self.assertEqual(get_vashya(8, 20.0), "keeta")
        # Sagittarius: <15 is manava, >=15 is chatushpada
        self.assertEqual(get_vashya(9, 10.0), "manava")
        self.assertEqual(get_vashya(9, 16.0), "chatushpada")
        
    def test_yoni_koota(self):
        # Same Yoni -> 4
        self.assertEqual(yoni_koota("horse", "horse")["score"], 4.0)
        # Hostile (dog vs deer) -> 0
        self.assertEqual(yoni_koota("dog", "deer")["score"], 0.0)
        
    def test_full_calculation(self):
        # Boy Moon at 120.5 (Leo, Magha Nakshatra)
        # Girl Moon at 220.5 (Scorpio, Anuradha Nakshatra)
        result = calculate_ashtakoota(120.5, 220.5)
        self.assertTrue(result["total_score"] >= 0)
        self.assertTrue(result["total_score"] <= 36.0)
        self.assertEqual(len(result["kootas"]), 8)
        self.assertEqual(result["conventions"]["system"], "ashtakoota")

if __name__ == '__main__':
    unittest.main()
