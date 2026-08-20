"""
Tests for the divisional-chart (Varga) engine — pure, swisseph-free.

These verify the *structural integrity* of each documented Parashari rule:
that outputs are always valid signs, that division boundaries fall where the
classical definition says they do, and that independent formulations of the
same rule agree (most importantly the Navamsa, which has a well-known
continuous closed form that must equal the modality/element construction).

They do NOT — and cannot, in this sandbox — certify that the encoded rules are
the *correct* classical rules; that is stage-1 work against trusted Jyotish
software. What they guarantee is that the implementation faithfully computes the
algorithm it documents, with no drift, off-by-one, or range violations.
"""
import unittest

from astrova_ephemeris import vargas as vg
from astrova_ephemeris import vedic_math as vm


# A dense longitude sweep reused by several invariant tests. Deliberately
# includes exact sign boundaries, exact fractional-degree division boundaries,
# and irrational-ish offsets to exercise floating-point edges.
def _sweep(step=0.1):
    x = 0.0
    out = []
    while x < 360.0:
        out.append(round(x, 6))
        x += step
    return out


class TestRegistry(unittest.TestCase):
    def test_shodasavarga_has_sixteen(self):
        self.assertEqual(len(vg.SHODASAVARGA), 16)
        self.assertEqual(len(vg.VARGA_SCHEMES), 16)

    def test_keys_match_order(self):
        self.assertEqual(list(vg.VARGA_SCHEMES.keys()), vg.SHODASAVARGA)

    def test_expected_keys_present(self):
        expected = ["D1", "D2", "D3", "D4", "D7", "D9", "D10", "D12",
                    "D16", "D20", "D24", "D27", "D30", "D40", "D45", "D60"]
        self.assertEqual(vg.SHODASAVARGA, expected)

    def test_division_counts(self):
        expected = {"D1": 1, "D2": 2, "D3": 3, "D4": 4, "D7": 7, "D9": 9,
                    "D10": 10, "D12": 12, "D16": 16, "D20": 20, "D24": 24,
                    "D27": 27, "D30": 30, "D40": 40, "D45": 45, "D60": 60}
        for key, n in expected.items():
            self.assertEqual(vg.VARGA_SCHEMES[key].divisions, n, key)

    def test_key_matches_division_count(self):
        # The "D<n>" key must equal the declared division count for every scheme.
        for key, scheme in vg.VARGA_SCHEMES.items():
            self.assertEqual(int(key[1:]), scheme.divisions, key)

    def test_every_rule_is_callable(self):
        for scheme in vg.VARGA_SCHEMES.values():
            self.assertTrue(callable(scheme.rule), scheme.key)


class TestSignRange(unittest.TestCase):
    """Every varga, for every longitude, must yield a valid sign 0..11."""

    def test_all_vargas_stay_in_range(self):
        for lon in _sweep(0.05):
            for key in vg.SHODASAVARGA:
                idx = vg.divisional_sign_index(lon, key)
                self.assertTrue(0 <= idx <= 11,
                                f"{key} @ {lon} -> {idx} out of range")

    def test_negative_and_over_360_normalize(self):
        # Longitudes outside [0,360) must wrap, not crash or escape the range.
        for lon in (-30.0, -0.0001, 360.0, 390.5, 720.25, -725.0):
            for key in vg.SHODASAVARGA:
                idx = vg.divisional_sign_index(lon, key)
                self.assertTrue(0 <= idx <= 11, f"{key} @ {lon}")

    def test_wrap_equivalence(self):
        # A longitude and that longitude + 360 must give identical vargas.
        for lon in (0.0, 12.3, 47.9, 199.999, 359.5):
            for key in vg.SHODASAVARGA:
                self.assertEqual(vg.divisional_sign_index(lon, key),
                                 vg.divisional_sign_index(lon + 360.0, key), key)


class TestPartHelper(unittest.TestCase):
    def test_part_lower_edges(self):
        # part index 0 at the very start of the sign.
        for n in (1, 2, 3, 7, 9, 12, 60):
            self.assertEqual(vg._part(0.0, n), 0)

    def test_part_boundaries(self):
        # Boundary at k*30/n belongs to slice k (half-open [lower, upper)).
        self.assertEqual(vg._part(10.0, 3), 1)   # 10° is the 2nd third
        self.assertEqual(vg._part(20.0, 3), 2)
        self.assertEqual(vg._part(15.0, 2), 1)   # exact half
        self.assertEqual(vg._part(3.0, 10), 1)   # 3° is the 2nd tenth

    def test_part_upper_guard(self):
        # d exactly at (or numerically above) the top clamps to n-1.
        for n in (2, 3, 9, 30, 60):
            self.assertEqual(vg._part(30.0, n), n - 1)
            self.assertEqual(vg._part(30.5, n), n - 1)

    def test_part_never_out_of_range(self):
        for n in (2, 3, 4, 7, 9, 10, 12, 16, 20, 24, 27, 40, 45, 60):
            for d in [i * 0.017 for i in range(int(30 / 0.017) + 5)]:
                p = vg._part(d, n)
                self.assertTrue(0 <= p <= n - 1, f"n={n} d={d} p={p}")


class TestD1Identity(unittest.TestCase):
    """D1 (Rashi) must be the identity map onto the natal sign."""

    def test_matches_sign_index(self):
        for lon in _sweep(0.1):
            self.assertEqual(vg.divisional_sign_index(lon, "D1"),
                             vm.sign_index(lon), lon)

    def test_case_insensitive_key(self):
        self.assertEqual(vg.divisional_sign_index(100.0, "d1"),
                         vg.divisional_sign_index(100.0, "D1"))


class TestNavamsaContinuous(unittest.TestCase):
    """
    The Navamsa has a famous closed form: because the 108 navamsas tile the
    whole zodiac in 3°20' steps, the D9 sign equals floor(longitude / 3°20') mod
    12. If the modality-based construction is right, it MUST equal this for every
    longitude. This is the strongest available internal check on D9.
    """

    def test_equals_continuous_formula(self):
        # Robust global closed form: floor(lon * 9 / 30) mod 12. Computed as
        # lon*9/30 (multiply first) rather than lon // (360/108): the latter
        # rounds the divisor up and would spuriously miss the exact navamsa
        # boundaries at 10deg, 20deg, 30deg ... That is a float-representation
        # artifact, NOT a rule discrepancy — 90/30 is exactly 3.0.
        for lon in _sweep(0.01):
            L = vm.normalize_longitude(lon)
            expected = int(L * 9.0 / 30.0) % 12
            self.assertEqual(vg.divisional_sign_index(lon, "D9"), expected, lon)

    def test_modality_start_equals_element_start(self):
        # Independent cross-check of the START sign: the element rule
        # (fire->Aries, earth->Capricorn, air->Libra, water->Cancer) must equal
        # the modality rule (movable->same, fixed->9th, dual->5th) for all signs.
        element_start = {0: 0, 1: 9, 2: 6, 3: 3}  # fire, earth, air, water
        for s in range(12):
            # start = navamsa of 0° of that sign
            lon = s * 30.0
            got = vg.divisional_sign_index(lon, "D9")
            self.assertEqual(got, element_start[s % 4], f"sign {s}")

    def test_known_navamsa_values(self):
        # 0° Aries -> Aries; 3°20' Aries -> Taurus; end of Aries -> Sagittarius.
        self.assertEqual(vg.divisional_sign_index(0.0, "D9"), 0)
        self.assertEqual(vg.divisional_sign_index(360.0 / 108.0, "D9"), 1)
        self.assertEqual(vg.divisional_sign_index(29.99, "D9"), 8)
        # 0° Taurus (fixed) starts at Capricorn.
        self.assertEqual(vg.divisional_sign_index(30.0, "D9"), 9)
        # 0° Gemini (dual) starts at Libra.
        self.assertEqual(vg.divisional_sign_index(60.0, "D9"), 6)


class TestEqualDivisionConstancy(unittest.TestCase):
    """
    For every equal-division varga (all except the unequal D30), the resulting
    sign must be constant across the interior of each 1/N slice and may only
    change at the slice boundary. We assert the sign at several interior points
    of each slice equals the sign at the slice's midpoint.
    """

    EQUAL = [k for k in vg.SHODASAVARGA if k != "D30"]

    def test_constant_within_each_slice(self):
        for key in self.EQUAL:
            n = vg.VARGA_SCHEMES[key].divisions
            width = 30.0 / n
            for s in range(12):
                base = s * 30.0
                for k in range(n):
                    lo = base + k * width
                    mid = base + (k + 0.5) * width
                    interior = [lo + width * f for f in (0.01, 0.25, 0.5, 0.75, 0.99)]
                    ref = vg.divisional_sign_index(mid, key)
                    for pt in interior:
                        self.assertEqual(vg.divisional_sign_index(pt, key), ref,
                                         f"{key} sign{s} slice{k} @ {pt}")

    def test_consecutive_slices_advance_by_one_where_expected(self):
        # For vargas whose rule is (start + part) % 12, consecutive parts differ
        # by exactly +1 sign. Covers D9, D10, D12, D16, D20, D24, D27, D40, D45,
        # and the fixed-start families. (Excludes D2 (only 2 target signs),
        # D3/D4 which advance by a fixed >1 step, D1, D30.)
        step_one = ["D9", "D10", "D12", "D16", "D20", "D24", "D27", "D40", "D45", "D60"]
        for key in step_one:
            n = vg.VARGA_SCHEMES[key].divisions
            width = 30.0 / n
            for s in range(12):
                base = s * 30.0
                prev = vg.divisional_sign_index(base + 0.5 * width, key)
                for k in range(1, n):
                    cur = vg.divisional_sign_index(base + (k + 0.5) * width, key)
                    self.assertEqual(cur, (prev + 1) % 12,
                                     f"{key} sign{s} slice{k}")
                    prev = cur


class TestHora(unittest.TestCase):
    """D2 Hora: only ever Cancer(3) or Leo(4)."""

    def test_only_two_target_signs(self):
        for lon in _sweep(0.1):
            self.assertIn(vg.divisional_sign_index(lon, "D2"), (3, 4), lon)

    def test_odd_sign_leo_then_cancer(self):
        # Aries (odd): 0-15 -> Leo(4), 15-30 -> Cancer(3).
        self.assertEqual(vg.divisional_sign_index(5.0, "D2"), 4)
        self.assertEqual(vg.divisional_sign_index(14.99, "D2"), 4)
        self.assertEqual(vg.divisional_sign_index(15.0, "D2"), 3)
        self.assertEqual(vg.divisional_sign_index(25.0, "D2"), 3)

    def test_even_sign_cancer_then_leo(self):
        # Taurus (even): 30-45 -> Cancer(3), 45-60 -> Leo(4).
        self.assertEqual(vg.divisional_sign_index(35.0, "D2"), 3)
        self.assertEqual(vg.divisional_sign_index(44.99, "D2"), 3)
        self.assertEqual(vg.divisional_sign_index(45.0, "D2"), 4)
        self.assertEqual(vg.divisional_sign_index(59.0, "D2"), 4)


class TestDrekkana(unittest.TestCase):
    """D3: 1st third -> same, 2nd -> 5th, 3rd -> 9th (trines)."""

    def test_aries_thirds(self):
        self.assertEqual(vg.divisional_sign_index(5.0, "D3"), 0)    # Aries
        self.assertEqual(vg.divisional_sign_index(15.0, "D3"), 4)   # Leo (5th)
        self.assertEqual(vg.divisional_sign_index(25.0, "D3"), 8)   # Sagittarius (9th)

    def test_always_trinal_to_sign(self):
        # Drekkana signs are the sign and its two trines (same, 5th, 9th =
        # s, s+4, s+8), which all share the same element -> (sign mod 4) is
        # preserved. (Note: mod 3 is NOT preserved; trines differ by 4 signs.)
        for lon in _sweep(0.1):
            s = vm.sign_index(lon)
            d3 = vg.divisional_sign_index(lon, "D3")
            self.assertEqual(d3 % 4, s % 4, lon)


class TestDwadashamsha(unittest.TestCase):
    """D12: 12 parts of 2°30', counted from the sign itself."""

    def test_aries_first_and_last(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D12"), 0)     # Aries
        self.assertEqual(vg.divisional_sign_index(2.5, "D12"), 1)     # Taurus
        self.assertEqual(vg.divisional_sign_index(29.99, "D12"), 11)  # Pisces


class TestDashamsha(unittest.TestCase):
    """D10: odd signs start at the sign, even signs at the 9th from it."""

    def test_odd_sign_starts_at_sign(self):
        self.assertEqual(vg.divisional_sign_index(1.0, "D10"), 0)   # Aries part0
        self.assertEqual(vg.divisional_sign_index(3.0, "D10"), 1)   # part1 -> Taurus

    def test_even_sign_starts_ninth(self):
        # Taurus (even, s=1): start = 9th from Taurus = Capricorn(9).
        self.assertEqual(vg.divisional_sign_index(31.0, "D10"), 9)
        self.assertEqual(vg.divisional_sign_index(33.0, "D10"), 10)  # next -> Aquarius


class TestTrimshamsha(unittest.TestCase):
    """
    D30: UNEQUAL 5/5/8/7/5 divisions to the five non-luminary planet signs.
    Never maps to Cancer(3) or Leo(4) (the Moon/Sun signs).
    """

    def test_never_cancer_or_leo(self):
        for lon in _sweep(0.05):
            self.assertNotIn(vg.divisional_sign_index(lon, "D30"), (3, 4), lon)

    def test_odd_sign_boundaries(self):
        # Aries (odd): Mars0 / Saturn(Aqu 10) / Jupiter(Sag 8) / Mercury(Gem 2) / Venus(Lib 6)
        self.assertEqual(vg.divisional_sign_index(2.0, "D30"), 0)    # 0-5
        self.assertEqual(vg.divisional_sign_index(5.0, "D30"), 10)   # 5-10
        self.assertEqual(vg.divisional_sign_index(9.99, "D30"), 10)
        self.assertEqual(vg.divisional_sign_index(10.0, "D30"), 8)   # 10-18
        self.assertEqual(vg.divisional_sign_index(17.99, "D30"), 8)
        self.assertEqual(vg.divisional_sign_index(18.0, "D30"), 2)   # 18-25
        self.assertEqual(vg.divisional_sign_index(24.99, "D30"), 2)
        self.assertEqual(vg.divisional_sign_index(25.0, "D30"), 6)   # 25-30
        self.assertEqual(vg.divisional_sign_index(29.99, "D30"), 6)

    def test_even_sign_boundaries(self):
        # Taurus (even): Venus(Tau 1)/Mercury(Vir 5)/Jupiter(Pis 11)/Saturn(Cap 9)/Mars(Sco 7)
        b = 30.0
        self.assertEqual(vg.divisional_sign_index(b + 2.0, "D30"), 1)    # 0-5
        self.assertEqual(vg.divisional_sign_index(b + 5.0, "D30"), 5)    # 5-12
        self.assertEqual(vg.divisional_sign_index(b + 11.99, "D30"), 5)
        self.assertEqual(vg.divisional_sign_index(b + 12.0, "D30"), 11)  # 12-20
        self.assertEqual(vg.divisional_sign_index(b + 19.99, "D30"), 11)
        self.assertEqual(vg.divisional_sign_index(b + 20.0, "D30"), 9)   # 20-25
        self.assertEqual(vg.divisional_sign_index(b + 24.99, "D30"), 9)
        self.assertEqual(vg.divisional_sign_index(b + 25.0, "D30"), 7)   # 25-30

    def test_span_widths_sum_to_thirty(self):
        # The five spans of each parity must tile the 30° sign exactly.
        odd = [5.0, 10.0, 18.0, 25.0, 30.0]
        even = [5.0, 12.0, 20.0, 25.0, 30.0]
        self.assertEqual(odd[-1], 30.0)
        self.assertEqual(even[-1], 30.0)
        self.assertEqual([b - a for a, b in zip([0] + odd[:-1], odd)],
                         [5.0, 5.0, 8.0, 7.0, 5.0])
        self.assertEqual([b - a for a, b in zip([0] + even[:-1], even)],
                         [5.0, 7.0, 8.0, 5.0, 5.0])


class TestShashtiamsha(unittest.TestCase):
    """D60: floor(2 x degrees) signs counted from the sign itself."""

    def test_aries_first_steps(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D60"), 0)    # Aries
        self.assertEqual(vg.divisional_sign_index(0.5, "D60"), 1)    # Taurus
        self.assertEqual(vg.divisional_sign_index(1.0, "D60"), 2)    # Gemini
        self.assertEqual(vg.divisional_sign_index(5.5, "D60"), 11)   # 11 -> Pisces

    def test_wraps_through_all_twelve(self):
        # 60 half-degree steps over Aries hit all 12 signs (5 times each).
        seen = {vg.divisional_sign_index(k * 0.5 + 0.01, "D60") for k in range(60)}
        self.assertEqual(seen, set(range(12)))


class TestFixedStartFamilies(unittest.TestCase):
    """D16/D45 (movable->Aries, fixed->Leo, dual->Sag) and
    D20 (movable->Aries, fixed->Sag, dual->Leo) start-sign checks."""

    def test_d16_starts(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D16"), 0)   # Aries movable
        self.assertEqual(vg.divisional_sign_index(30.0, "D16"), 4)  # Taurus fixed -> Leo
        self.assertEqual(vg.divisional_sign_index(60.0, "D16"), 8)  # Gemini dual -> Sag

    def test_d45_starts(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D45"), 0)
        self.assertEqual(vg.divisional_sign_index(30.0, "D45"), 4)
        self.assertEqual(vg.divisional_sign_index(60.0, "D45"), 8)

    def test_d20_starts(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D20"), 0)   # movable -> Aries
        self.assertEqual(vg.divisional_sign_index(30.0, "D20"), 8)  # fixed -> Sag
        self.assertEqual(vg.divisional_sign_index(60.0, "D20"), 4)  # dual -> Leo

    def test_d24_starts(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D24"), 4)   # odd -> Leo
        self.assertEqual(vg.divisional_sign_index(30.0, "D24"), 3)  # even -> Cancer

    def test_d27_element_starts(self):
        # fire->Aries, earth->Cancer, air->Libra, water->Capricorn
        self.assertEqual(vg.divisional_sign_index(0.0, "D27"), 0)    # Aries fire
        self.assertEqual(vg.divisional_sign_index(30.0, "D27"), 3)   # Taurus earth -> Cancer
        self.assertEqual(vg.divisional_sign_index(60.0, "D27"), 6)   # Gemini air -> Libra
        self.assertEqual(vg.divisional_sign_index(90.0, "D27"), 9)   # Cancer water -> Capricorn

    def test_d40_starts(self):
        self.assertEqual(vg.divisional_sign_index(0.0, "D40"), 0)   # odd -> Aries
        self.assertEqual(vg.divisional_sign_index(30.0, "D40"), 6)  # even -> Libra


class TestChaturthamsha(unittest.TestCase):
    """D4: 4 parts of 7°30', mapping to the kendras (same/4th/7th/10th)."""

    def test_aries_kendras(self):
        self.assertEqual(vg.divisional_sign_index(3.0, "D4"), 0)    # Aries
        self.assertEqual(vg.divisional_sign_index(10.0, "D4"), 3)   # Cancer (4th)
        self.assertEqual(vg.divisional_sign_index(17.0, "D4"), 6)   # Libra (7th)
        self.assertEqual(vg.divisional_sign_index(25.0, "D4"), 9)   # Capricorn (10th)

    def test_always_kendra_to_sign(self):
        # Every D4 sign is a kendra from the natal sign (differs by a multiple
        # of 3 signs), so (sign mod 3) is preserved.
        for lon in _sweep(0.1):
            s = vm.sign_index(lon)
            self.assertEqual(vg.divisional_sign_index(lon, "D4") % 3, s % 3, lon)


class TestSaptamsha(unittest.TestCase):
    """D7: 7 parts; odd signs start from the sign, even signs from the 7th."""

    def test_odd_sign_starts_at_sign(self):
        # Aries (odd): first saptamsha -> Aries, advancing by one per part.
        self.assertEqual(vg.divisional_sign_index(2.0, "D7"), 0)    # Aries part0
        self.assertEqual(vg.divisional_sign_index(6.0, "D7"), 1)    # Taurus part1

    def test_even_sign_starts_seventh(self):
        # Taurus (even, s=1): start = 7th from Taurus = Scorpio(7).
        self.assertEqual(vg.divisional_sign_index(31.0, "D7"), 7)   # Scorpio part0
        self.assertEqual(vg.divisional_sign_index(35.0, "D7"), 8)   # Sagittarius part1


class TestPublicApi(unittest.TestCase):
    def test_sign_info_shape(self):
        info = vg.sign_info(0)
        self.assertEqual(info, {"number": 1, "name": "Aries",
                                "sanskrit": "Mesha", "lord": "mars"})

    def test_sign_info_wraps(self):
        self.assertEqual(vg.sign_info(12), vg.sign_info(0))
        self.assertEqual(vg.sign_info(-1), vg.sign_info(11))

    def test_divisional_placement_shape(self):
        p = vg.divisional_placement(100.0, "D9")
        self.assertEqual(p["varga"], "D9")
        self.assertEqual(p["name"], "Navamsa")
        self.assertEqual(p["divisions"], 9)
        self.assertIn("signifies", p)
        self.assertIn("sign", p)
        self.assertIn("name", p["sign"])

    def test_all_divisional_signs_covers_set(self):
        allsigns = vg.all_divisional_signs(123.456)
        self.assertEqual(set(allsigns.keys()), set(vg.SHODASAVARGA))
        for info in allsigns.values():
            self.assertIn("name", info)
            self.assertIn("lord", info)

    def test_divisional_chart_maps_positions(self):
        positions = {"sun": 0.0, "moon": 45.0, "mars": 120.0}
        chart = vg.divisional_chart(positions, "D1")
        self.assertEqual(chart["sun"]["name"], "Aries")
        self.assertEqual(chart["moon"]["name"], "Taurus")   # 45° -> Taurus
        self.assertEqual(chart["mars"]["name"], "Leo")      # 120° -> Leo

    def test_divisional_chart_is_pure_lookup(self):
        # divisional_chart must not invent bodies or drop any.
        positions = {"a": 10.0, "b": 200.0, "c": 359.9}
        chart = vg.divisional_chart(positions, "D9")
        self.assertEqual(set(chart.keys()), {"a", "b", "c"})

    def test_unknown_key_raises(self):
        with self.assertRaises(KeyError):
            vg.divisional_sign_index(10.0, "D99")


class TestConventions(unittest.TestCase):
    def test_conventions_shape(self):
        c = vg.conventions()
        self.assertEqual(c["system"], "shodasavarga")
        self.assertEqual(c["tradition"], "parashari")
        self.assertEqual(c["count"], 16)
        self.assertEqual(len(c["vargas"]), 16)
        # Verification caveat must be present and honest.
        self.assertIn("cross-check", c["verification"])

    def test_conventions_entries(self):
        c = vg.conventions()
        keys = [v["key"] for v in c["vargas"]]
        self.assertEqual(keys, vg.SHODASAVARGA)
        for v in c["vargas"]:
            self.assertIn("divisions", v)
            self.assertIn("signifies", v)


class TestDeterminism(unittest.TestCase):
    def test_repeatable(self):
        for lon in (0.0, 33.33, 128.7, 359.99):
            first = vg.all_divisional_signs(lon)
            for _ in range(3):
                self.assertEqual(vg.all_divisional_signs(lon), first, lon)

    def test_json_serializable(self):
        import json
        payload = {
            "conventions": vg.conventions(),
            "signs": vg.all_divisional_signs(200.0),
            "placement": vg.divisional_placement(200.0, "D9"),
        }
        restored = json.loads(json.dumps(payload))
        self.assertEqual(restored["conventions"]["count"], 16)
        self.assertEqual(len(restored["signs"]), 16)


class TestPropertySweep(unittest.TestCase):
    """Broad randomized-ish sweep asserting the universal invariants hold
    together for tens of thousands of (longitude, varga) pairs."""

    def test_universal_invariants(self):
        step = 0.013  # ~27,000 longitudes, none landing exactly on nice fractions
        lon = 0.0
        count = 0
        while lon < 360.0:
            s = vm.sign_index(lon)
            for key in vg.SHODASAVARGA:
                idx = vg.divisional_sign_index(lon, key)
                self.assertTrue(0 <= idx <= 11)
                count += 1
            # D1 identity holds pointwise inside the sweep.
            self.assertEqual(vg.divisional_sign_index(lon, "D1"), s)
            # D9 continuous identity holds pointwise (robust multiply-first form).
            self.assertEqual(vg.divisional_sign_index(lon, "D9"),
                             int(lon * 9.0 / 30.0) % 12)
            lon += step
        self.assertGreater(count, 400_000)


if __name__ == "__main__":
    unittest.main(verbosity=2)
