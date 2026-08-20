"""
The Swiss Ephemeris engine — Astrova's authoritative astronomical layer.

This is the ONLY module that imports `swisseph`. Everything else in Astrova
talks to the language-neutral `StructuredChart` contract, never to Swiss
Ephemeris APIs directly (Astrova requirement #17).

Guarantees (requirements #3, #5, #6, #7, #11, #14, #15):
  * Planetary positions come exclusively from Swiss Ephemeris. Nothing is
    mocked, approximated, or LLM-derived.
  * Sidereal / Lahiri (Chitrapaksha) is configured EXPLICITLY, never implicit.
  * If pyswisseph is missing               -> SwissEphemerisUnavailableError.
  * If .se1 files are missing in swieph mode -> EphemerisDataMissingError.
  * If Swiss Ephemeris silently falls back to Moshier -> SilentFallbackDetectedError.
  * Full precision is retained internally; the contract rounds only display fields.
  * Every chart carries the exact config, flags, ayanamsha and versions used.
"""

from __future__ import annotations

import os
from typing import List, Tuple

from .config import CalculationConfig, ephe_path_from_env
from .bodies import BODIES, Body
from .contract import (
    BirthData,
    SignPlacement,
    NakshatraPlacement,
    PlanetPosition,
    Angle,
    HouseCusp,
    CalculationMeta,
    StructuredChart,
)
from .errors import (
    SwissEphemerisUnavailableError,
    EphemerisDataMissingError,
    SilentFallbackDetectedError,
    EphemerisCalculationError,
    ConfigurationError,
)
from . import vedic_math as vm
from . import invariants


# --- name -> Swiss Ephemeris constant resolution --------------------------- #
_AYANAMSHA_SIDM = {
    "lahiri": "SIDM_LAHIRI",
    "raman": "SIDM_RAMAN",
    "krishnamurti": "SIDM_KRISHNAMURTI",
    "fagan_bradley": "SIDM_FAGAN_BRADLEY",
    "true_chitra": "SIDM_TRUE_CITRA",
}


def _import_swe():
    """Import pyswisseph or fail loudly. Never substitutes another backend."""
    try:
        import swisseph as swe  # type: ignore
    except Exception as exc:  # noqa: BLE001
        raise SwissEphemerisUnavailableError(
            "pyswisseph is not installed / importable. It is the ONLY supported "
            "astronomical backend for Astrova. Install it with:\n"
            "    pip install pyswisseph\n"
            "Astrova will not fabricate or approximate planetary data."
        ) from exc
    return swe


def _versions(swe) -> Tuple[str, str]:
    swiss = str(getattr(swe, "version", "unknown"))
    try:
        from importlib.metadata import version as _pkg_version
        pyswe = _pkg_version("pyswisseph")
    except Exception:  # noqa: BLE001
        pyswe = "unknown"
    return swiss, pyswe


def _sign_placement(lon: float) -> SignPlacement:
    r = vm.rashi(lon)
    return SignPlacement(r["number"], r["name"], r["sanskrit"], r["lord"], r["degree_in_sign"])


def _nak_placement(lon: float) -> NakshatraPlacement:
    n = vm.nakshatra(lon)
    return NakshatraPlacement(
        n["number"], n["name"], n["lord"], n["deity"], n["symbol"], n["pada"],
        n["degree_in_nakshatra"],
    )


def _normalize_cusps(cusps) -> List[float]:
    """Return exactly 12 cusp longitudes for houses 1..12, tolerating the
    1-based (len 13, index 0 unused) and 0-based (len 12) pyswisseph shapes."""
    c = list(cusps)
    if len(c) == 13:
        return [float(x) for x in c[1:13]]
    if len(c) >= 12:
        return [float(x) for x in c[0:12]]
    raise EphemerisCalculationError(f"unexpected house cusp count: {len(c)}")


def _house_of_longitude(lon: float, cusps: List[float]) -> int:
    """House index (1..12) containing `lon`, for cusp-based systems."""
    lon = vm.normalize_longitude(lon)
    for i in range(12):
        start = cusps[i]
        end = cusps[(i + 1) % 12]
        span = (end - start) % 360.0
        offset = (lon - start) % 360.0
        if offset < span or (span == 0 and offset == 0):
            return i + 1
    return 12  # numerical edge fallback (span accumulation)


class EphemerisEngine:
    """Configured Swiss Ephemeris session. Construct once, reuse per request."""

    def __init__(self, config: CalculationConfig | None = None, ephe_path: str | None = None):
        self.config = config or CalculationConfig()
        self.swe = _import_swe()
        self.ephe_path = ephe_path if ephe_path is not None else ephe_path_from_env()

        # Resolve mode flag
        mode_flags = {
            "swieph": getattr(self.swe, "FLG_SWIEPH"),
            "moshier": getattr(self.swe, "FLG_MOSEPH"),
            "jpl": getattr(self.swe, "FLG_JPLEPH"),
        }
        self._mode_flag = mode_flags[self.config.ephemeris_mode]
        self._flags = self._mode_flag | self.swe.FLG_SIDEREAL | self.swe.FLG_SPEED

        # Data files are mandatory in swieph/jpl mode: fail early & clearly.
        if self.config.ephemeris_mode in ("swieph", "jpl"):
            if not self.ephe_path:
                raise EphemerisDataMissingError(
                    f"ASTROVA_EPHE_PATH is not set but ephemeris_mode="
                    f"{self.config.ephemeris_mode!r} requires Swiss Ephemeris data "
                    f"files (.se1). Download them (see README) or set "
                    f"ASTROVA_EPHEMERIS_MODE=moshier for a lower-precision smoke test."
                )
            if not os.path.isdir(self.ephe_path):
                raise EphemerisDataMissingError(
                    f"Ephemeris data folder not found: {self.ephe_path!r}"
                )
            self.swe.set_ephe_path(self.ephe_path)

        # Explicitly configure the sidereal ayanamsha (never implicit).
        sidm_name = _AYANAMSHA_SIDM.get(self.config.ayanamsha)
        if sidm_name is None or not hasattr(self.swe, sidm_name):
            raise ConfigurationError(f"Unsupported ayanamsha: {self.config.ayanamsha!r}")
        self.swe.set_sid_mode(getattr(self.swe, sidm_name), 0, 0)

        # Node constant
        self._node_const = getattr(
            self.swe, "TRUE_NODE" if self.config.node_type == "true" else "MEAN_NODE"
        )

    # -- low-level ---------------------------------------------------------
    def _ephemeris_used(self, retflag: int) -> str:
        if retflag & self.swe.FLG_MOSEPH:
            return "moshier"
        if retflag & self.swe.FLG_JPLEPH:
            return "jpl"
        if retflag & self.swe.FLG_SWIEPH:
            return "swieph"
        return "unknown"

    def _calc(self, jd_ut: float, ipl: int) -> Tuple[tuple, int]:
        SweError = getattr(self.swe, "Error", Exception)
        try:
            xx, retflag = self.swe.calc_ut(jd_ut, ipl, self._flags)
        except SweError as exc:  # noqa: BLE001
            raise EphemerisCalculationError(
                f"Swiss Ephemeris calc_ut failed for body {ipl}: {exc}"
            ) from exc
        if retflag < 0:
            raise EphemerisCalculationError(
                f"Swiss Ephemeris returned error flag {retflag} for body {ipl}"
            )
        # HARD-FAIL on silent precision downgrade (requirement #14).
        if self.config.ephemeris_mode == "swieph" and (retflag & self.swe.FLG_MOSEPH):
            raise SilentFallbackDetectedError(
                f"Requested swieph but Swiss Ephemeris used Moshier for body {ipl} "
                f"(data files missing/incomplete on {self.ephe_path!r}). Refusing "
                f"to emit silently-downgraded data."
            )
        return xx, retflag

    def julian_day(self, utc_dt) -> float:
        """Authoritative Julian Day (UT) via Swiss Ephemeris' own swe.julday.
        `utc_dt` must be a UTC-aware datetime. Cross-checked against julian.py."""
        greg = getattr(self.swe, "GREG_CAL", 1)
        hour = utc_dt.hour + utc_dt.minute / 60.0 + utc_dt.second / 3600.0 \
            + utc_dt.microsecond / 3.6e9
        return float(self.swe.julday(utc_dt.year, utc_dt.month, utc_dt.day, hour, greg))

    def ayanamsha(self, jd_ut: float) -> float:
        try:
            res = self.swe.get_ayanamsa_ex_ut(jd_ut, self._flags)
            return float(res[1] if isinstance(res, (tuple, list)) else res)
        except Exception:  # noqa: BLE001
            return float(self.swe.get_ayanamsa_ut(jd_ut))

    def _houses(self, jd_ut: float, lat: float, lon: float):
        code = self.config.house_system_code
        SweError = getattr(self.swe, "Error", Exception)
        for hsys in (code.encode("ascii"), ord(code)):
            try:
                return self.swe.houses_ex(jd_ut, lat, lon, hsys, self.swe.FLG_SIDEREAL)
            except (TypeError, SweError):
                continue
        raise EphemerisCalculationError("swe.houses_ex failed for both bytes and int hsys")

    # -- high level --------------------------------------------------------
    def build_chart(self, birth: BirthData, jd_ut: float, jd_crosscheck: float,
                    resolved_time) -> StructuredChart:
        """Compute the full sidereal chart. Runs invariants before returning."""
        swiss_v, pyswe_v = _versions(self.swe)

        # Ascendant + houses (sidereal)
        cusps_raw, ascmc = self._houses(jd_ut, birth.latitude, birth.longitude)
        cusps = _normalize_cusps(cusps_raw)
        asc_lon = vm.normalize_longitude(float(ascmc[0]))
        mc_lon = vm.normalize_longitude(float(ascmc[1]))
        asc_sign_idx = vm.sign_index(asc_lon)

        whole_sign = self.config.house_system == "whole_sign"
        if whole_sign:
            cusps = [((asc_sign_idx + i) % 12) * 30.0 for i in range(12)]

        houses: List[HouseCusp] = []
        for i in range(12):
            clon = vm.normalize_longitude(cusps[i])
            houses.append(HouseCusp(house=i + 1, sidereal_longitude=clon,
                                    sign_number=vm.sign_index(clon) + 1))

        # Planets
        planets: List[PlanetPosition] = []
        ephem_used_seen = set()
        rahu_lon = None
        rahu_speed = None
        rahu_retro = None
        rahu_dist = None
        for body in BODIES:
            if body.is_derived:
                continue  # Ketu handled after Rahu
            ipl = self._node_const if body.is_node else getattr(self.swe, body.swe_const)
            xx, retflag = self._calc(jd_ut, ipl)
            ephem_used_seen.add(self._ephemeris_used(retflag))
            lon = vm.normalize_longitude(float(xx[0]))
            lat = float(xx[1])
            dist = float(xx[2])
            speed = float(xx[3])
            planets.append(self._make_planet(body, lon, lat, dist, speed, asc_sign_idx,
                                              whole_sign, cusps))
            if body.is_node:
                rahu_lon, rahu_speed, rahu_retro, rahu_dist = lon, speed, speed < 0, dist

        # Ketu = Rahu + 180 (derived; standard Vedic convention)
        if rahu_lon is None:
            raise EphemerisCalculationError("Rahu (node) was not computed; cannot derive Ketu.")
        ketu_body = next(b for b in BODIES if b.id == "ketu")
        ketu_lon = vm.normalize_longitude(rahu_lon + 180.0)
        planets.append(self._make_planet(ketu_body, ketu_lon, 0.0, rahu_dist, rahu_speed,
                                          asc_sign_idx, whole_sign, cusps, retro=rahu_retro))

        used = ephem_used_seen.pop() if len(ephem_used_seen) == 1 else "mixed"

        meta = CalculationMeta(
            config=self.config.to_dict(),
            ayanamsha_name=self.config.ayanamsha,
            ayanamsha_value_deg=self.ayanamsha(jd_ut),
            julian_day_ut=jd_ut,
            julian_day_crosscheck=jd_crosscheck,
            utc_iso=resolved_time.utc_iso,
            local_iso=resolved_time.local_iso,
            iana_timezone=resolved_time.iana_timezone,
            utc_offset_hours=resolved_time.utc_offset_hours,
            tzname=resolved_time.tzname,
            dst_ambiguous=resolved_time.is_ambiguous,
            dst_nonexistent=resolved_time.is_nonexistent,
            swe_flags=self._flags,
            ephemeris_actually_used=used,
            swiss_ephemeris_version=swiss_v,
            pyswisseph_version=pyswe_v,
        )

        chart = StructuredChart(
            birth=birth.to_dict(),
            meta=meta,
            ascendant=Angle(asc_lon, _sign_placement(asc_lon), _nak_placement(asc_lon)),
            midheaven=Angle(mc_lon, _sign_placement(mc_lon), _nak_placement(mc_lon)),
            planets=planets,
            houses=houses,
        )

        # Reject anything that fails its own invariants.
        invariants.validate_structured_chart(chart, self.config)
        return chart

    def _make_planet(self, body: Body, lon: float, lat: float, dist: float, speed: float,
                     asc_sign_idx: int, whole_sign: bool, cusps: List[float],
                     retro: bool | None = None) -> PlanetPosition:
        if whole_sign:
            house = ((vm.sign_index(lon) - asc_sign_idx) % 12) + 1
        else:
            house = _house_of_longitude(lon, cusps)
        return PlanetPosition(
            body_id=body.id,
            display=body.display,
            sidereal_longitude=lon,
            latitude=lat,
            distance_au=dist,
            speed_longitude=speed,
            retrograde=(speed < 0) if retro is None else retro,
            sign=_sign_placement(lon),
            nakshatra=_nak_placement(lon),
            house=house,
        )

    def close(self) -> None:
        try:
            self.swe.close()
        except Exception:  # noqa: BLE001
            pass
