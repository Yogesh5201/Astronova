"""
Pipeline orchestrator — the high-level entry point for a chart calculation.

    BirthData
      -> historical timezone resolution (timezone.py)
      -> UTC
      -> Julian Day (Swiss Ephemeris authoritative + pure cross-check)
      -> Swiss Ephemeris engine (sidereal / Lahiri)
      -> validated StructuredChart

This is what the rest of Astrova calls. It imports the native engine, so it is
NOT part of the offline-testable layer. Downstream (AI, app) consume the
returned `StructuredChart` — never Swiss Ephemeris directly.
"""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date, datetime
from typing import Optional

from .config import CalculationConfig
from .contract import BirthData, StructuredChart
from .timezone import local_to_utc
from .julian import julian_day_ut
from .engine import EphemerisEngine
from . import dasha as _dasha
from . import vargas as _vargas
from . import aspects as _aspects
from . import dignities as _dignities
from . import combustion as _combustion
from . import ashtakavarga as _ashtakavarga
from . import gochara as _gochara
from . import shadbala as _shadbala
from . import yogas as _yogas
from . import report as _report
from . import vedic_math as _vm


def calculate_chart(
    birth: BirthData,
    *,
    config: Optional[CalculationConfig] = None,
    ephe_path: Optional[str] = None,
    engine: Optional[EphemerisEngine] = None,
    dasha_levels: int = 2,
) -> StructuredChart:
    """
    Compute a full sidereal chart for `birth`.

    `config` defaults to CalculationConfig.from_env() (ASTROVA_* variables).
    Pass an explicit `config` for deterministic/programmatic use (tests).
    Pass a pre-built `engine` to reuse a configured Swiss Ephemeris session.

    `dasha_levels` controls the attached Vimshottari timeline depth:
    1 = Mahadasha only, 2 = +Antardasha (default), 3 = +Pratyantardasha,
    0 = skip. The timeline is a PURE derivation from the engine's Moon
    longitude — it adds no astronomical data, only *when* each period runs.
    """
    config = config or CalculationConfig.from_env()

    resolved = local_to_utc(
        birth.year, birth.month, birth.day,
        birth.hour, birth.minute, birth.second,
        iana_timezone=birth.iana_timezone,
        fold=birth.fold,
    )
    utc_dt = datetime.fromisoformat(resolved.utc_iso)

    jd_crosscheck = julian_day_ut(utc_dt)

    eng = engine or EphemerisEngine(config=config, ephe_path=ephe_path)
    jd_ut = eng.julian_day(utc_dt)

    chart = eng.build_chart(birth, jd_ut, jd_crosscheck, resolved)

    if dasha_levels and dasha_levels >= 1:
        chart = replace(chart, dashas=_vimshottari_timeline(chart, utc_dt, dasha_levels))

    return chart


def _vimshottari_timeline(chart: StructuredChart, utc_dt: datetime, levels: int) -> Optional[dict]:
    """Build the serialized Vimshottari timeline from the chart's Moon longitude.

    Returns None (rather than fabricating anything) if the Moon is somehow
    absent — consistent with Astrova's "never invent" rule."""
    moon = next((p for p in chart.planets if p.body_id == "moon"), None)
    if moon is None:
        return None
    periods = _dasha.build_vimshottari(utc_dt, moon.sidereal_longitude, levels=levels)
    return {
        "conventions": _dasha.conventions(),
        "moon_longitude": moon.sidereal_longitude,
        "mahadashas": [p.to_dict() for p in periods],
    }


def chart_to_json(chart: StructuredChart, *, indent: int = 2) -> str:
    """Serialize a StructuredChart to the language-neutral JSON contract."""
    return json.dumps(chart.to_dict(), indent=indent, ensure_ascii=False)


def divisional_charts(chart: StructuredChart, keys=None) -> dict:
    """Map the chart's Lagna + planets into one or more divisional charts (vargas).

    A PURE derivation from longitudes ALREADY present in the chart — it adds no
    astronomical data, only re-expresses existing positions in each varga. This
    is intentionally opt-in (not attached to StructuredChart) so the boundary
    contract stays lean; the AI/app layer calls it for the specific vargas it
    needs.

    `keys` defaults to the full Shodasavarga; pass a subset like ["D1", "D9"].
    Returns {conventions, positions, charts: {KEY: {body_id: sign_info}}},
    where `body_id` is "ascendant" for the Lagna and the planet id otherwise.

    Like the varga engine itself, the SIGN outputs are documented Parashari
    rules that remain **pending stage-1 independent cross-check** against trusted
    Jyotish software before production trust (see vargas.conventions()).
    """
    keys = list(_vargas.SHODASAVARGA) if keys is None else [k.upper() for k in keys]
    positions = {"ascendant": chart.ascendant.sidereal_longitude}
    positions.update({p.body_id: p.sidereal_longitude for p in chart.planets})
    return {
        "conventions": _vargas.conventions(),
        "positions": positions,
        "charts": {k: _vargas.divisional_chart(positions, k) for k in keys},
    }


def planetary_aspects(chart: StructuredChart, *,
                      node_aspects: str = _aspects.DEFAULT_NODE_ASPECTS) -> dict:
    """Compute the graha drishti (planetary aspects) for a chart's Lagna + planets.

    A PURE, whole-sign derivation from positions ALREADY in the chart — it adds no
    astronomical data, only the classical aspect geometry. Intentionally opt-in
    (not attached to StructuredChart) so the boundary contract stays lean.

    `node_aspects` selects the disputed Rahu/Ketu convention (default the
    conservative "seventh_only"; see aspects.conventions()). Returns:

        {
          "conventions":     {...},                 # includes the node caveat
          "positions":       {body_id: sign_number 1..12},   # incl. "ascendant"
          "aspects":         [{from, to, nth, special}, ...], # directed edges
          "signs_aspected":  {graha: [sign_number, ...]},     # grahas only
          "houses_aspected": {graha: [house_number, ...]},    # grahas, rel. Lagna
        }

    The ascendant is a valid aspect *target* (a planet can aspect the Lagna) but
    casts nothing itself, so it never appears as an aspect source or in the
    signs/houses-aspected maps. Only the WHOLE-SIGN aspect is computed; the Mars/
    Jupiter/Saturn special aspects are undisputed classical rules while the nodal
    convention is flagged for expert review (see aspects.conventions()).
    """
    asc_sign = _vm.sign_index(chart.ascendant.sidereal_longitude)
    sign_by_body = {"ascendant": asc_sign}
    sign_by_body.update(
        {p.body_id: _vm.sign_index(p.sidereal_longitude) for p in chart.planets}
    )
    grahas = {b: s for b, s in sign_by_body.items() if b in _aspects.GRAHAS}
    return {
        "conventions": _aspects.conventions(node_aspects=node_aspects),
        "positions": {b: s + 1 for b, s in sign_by_body.items()},
        "aspects": _aspects.aspects_between(sign_by_body, node_aspects=node_aspects),
        "signs_aspected": {
            b: sorted(x + 1 for x in _aspects.signs_aspected_by(b, s, node_aspects=node_aspects))
            for b, s in grahas.items()
        },
        "houses_aspected": {
            b: sorted(_aspects.houses_aspected_by(b, s, asc_sign, node_aspects=node_aspects))
            for b, s in grahas.items()
        },
    }


def _combustion_block(chart: StructuredChart) -> dict:
    """Combustion (asta) states for the chart's combustible grahas — a PURE
    derivation from positions ALREADY in the chart (each graha's and the Sun's
    sidereal longitude, plus the retrograde flag). It rides inside the dignities
    payload because combustion is a classical graha-condition alongside dignity;
    it adds no astronomical data and does not change the report's section set (so
    no contract/version change). Degrades honestly to ``{available: False, ...}``
    when the Sun is absent from a partial chart — never fabricated.
    """
    sun = next((p for p in chart.planets if p.body_id == _combustion.REFERENCE), None)
    if sun is None:
        return {"available": False,
                "reason": "combustion requires the Sun's position (absent from this chart)"}
    states = {
        p.body_id: _combustion.combustion_state(
            p.body_id, p.sidereal_longitude, sun.sidereal_longitude,
            retrograde=bool(p.retrograde),
        )
        for p in chart.planets if p.body_id in _combustion.COMBUSTIBLE
    }
    excluded = sorted({
        p.body_id for p in chart.planets
        if p.body_id == _combustion.REFERENCE or p.body_id in _combustion.NODES
    })
    return {
        "conventions": _combustion.conventions(),
        "reference": _combustion.REFERENCE,
        "states": states,
        "excluded": {"bodies": excluded, "reason": _combustion.EXCLUSION_REASON},
    }


def planetary_dignities(chart: StructuredChart) -> dict:
    """Compute classical dignities & relationships for a chart's classical grahas.

    A PURE derivation from positions ALREADY in the chart — it adds no
    astronomical data, only the classical dignity/relationship rules. Opt-in
    (not attached to StructuredChart) so the boundary contract stays lean.

    Restricted to the SEVEN classical grahas (Sun..Saturn). Rahu/Ketu are
    EXCLUDED on purpose — their dignities are genuinely disputed and Astrova will
    not fabricate them (they are reported under `excluded`). Returns:

        {
          "conventions":            {...},              # includes the node caveat
          "dignities":              {graha: {..dignity_at result..}},
          "compound_relationships": [{planet, other, natural, temporal,
                                      score, relation}, ...],   # panchadha maitri
          "combustion":             {reference:"sun", states:{graha:{separation,
                                      orb, combust, retrograde, ...}}, excluded,
                                      conventions} OR {available:False, reason},
          "excluded":               {"bodies": [...], "reason": "..."},
        }

    `dignities[g].dignity` is one of exalted / debilitated / moolatrikona /
    own_sign / friendly_sign / neutral_sign / inimical_sign (precedence in that
    order). `compound_relationships` is the directed five-fold matrix over every
    ordered pair of the classical grahas present. Degree boundaries (esp.
    Mercury's moolatrikona) and any nodal handling are flagged for expert review
    (see dignities.conventions()).
    """
    present = [p for p in chart.planets if p.body_id in _dignities.CLASSICAL_GRAHAS]
    sign_by_body = {p.body_id: _vm.sign_index(p.sidereal_longitude) for p in present}
    dig = {
        p.body_id: _dignities.dignity_at(p.body_id, p.sidereal_longitude)
        for p in present
    }
    ids = sorted(sign_by_body)
    compound = [
        _dignities.compound_relation(a, b, sign_by_body[a], sign_by_body[b])
        for a in ids for b in ids if a != b
    ]
    excluded = sorted({p.body_id for p in chart.planets if p.body_id in _dignities.NODES})
    return {
        "conventions": _dignities.conventions(),
        "dignities": dig,
        "compound_relationships": compound,
        "combustion": _combustion_block(chart),
        "excluded": {
            "bodies": excluded,
            "reason": "nodal (Rahu/Ketu) dignities are disputed and out of scope",
        },
    }


def ashtakavarga_charts(chart: StructuredChart) -> dict:
    """Compute the Ashtakavarga (bindu / benefic-point) tallies for a chart.

    A PURE derivation from the whole-sign positions ALREADY in the chart — it
    adds no astronomical data, only the classical bindu arithmetic. Opt-in (not
    attached to StructuredChart) so the boundary contract stays lean.

    Ashtakavarga needs all EIGHT contributors — the seven classical grahas
    (Sun..Saturn) plus the Lagna. If the chart is missing any classical graha
    this HARD-FAILS with a ValueError rather than fabricating a position
    (Astrova's "never invent" rule); the underlying engine names what is absent.
    Rahu/Ketu are not contributors and are ignored. Returns:

        {
          "conventions": {...},                       # includes the pending-cross-check caveat
          "positions":   {contributor: sign_number 1..12},   # the 8 contributors, incl. "ascendant"
          "bhinna":      {graha: {"bindus": [12 ints, Aries..Pisces], "total": int}},
          "sarva":       {"bindus": [12 ints, Aries..Pisces], "total": 337},
        }

    `bindus` arrays are 0-based by sign (index 0 = Aries .. 11 = Pisces), matching
    vedic_math.sign_index. Each Bhinnashtakavarga value is 0..8; the seven per-
    planet totals are the classical 48/49/39/54/56/52/39 and the Sarvashtakavarga
    sums to 337. The individual benefic-place cells remain pending stage-1
    independent cross-check before production trust (see ashtakavarga.conventions()).
    """
    sign_by_contributor = {_ashtakavarga.ASCENDANT: _vm.sign_index(chart.ascendant.sidereal_longitude)}
    sign_by_contributor.update({
        p.body_id: _vm.sign_index(p.sidereal_longitude)
        for p in chart.planets if p.body_id in _ashtakavarga.CLASSICAL_GRAHAS
    })
    bhinna = _ashtakavarga.all_bhinna(sign_by_contributor)   # raises if a contributor is missing
    sarva = _ashtakavarga.sarvashtakavarga(sign_by_contributor)
    return {
        "conventions": _ashtakavarga.conventions(),
        "positions": {c: sign_by_contributor[c] + 1 for c in _ashtakavarga.CONTRIBUTORS},
        "bhinna": {
            p: {"bindus": list(bhinna[p]), "total": sum(bhinna[p])}
            for p in _ashtakavarga.CLASSICAL_GRAHAS
        },
        "sarva": {"bindus": list(sarva), "total": sum(sarva)},
    }


def gochara_transits(natal_chart: StructuredChart, transit_chart: StructuredChart, *,
                     reference: str = "moon", use_vedha: bool = True,
                     use_ashtakavarga: bool = True) -> dict:
    """Compute Gochara (transits): how the `transit_chart` planets sit relative to
    the `natal_chart`, judged by house from the natal Moon (or Lagna).

    A PURE derivation from positions ALREADY in the two charts — it adds no
    astronomical data, only the classical whole-sign transit geometry and
    verdicts. Opt-in (not attached to StructuredChart). Two real charts are
    required: `natal_chart` supplies the reference sign (and, for Ashtakavarga
    strength, the natal Bhinnashtakavarga), while `transit_chart` supplies the
    current planet positions.

    `reference` is "moon" (Chandra Lagna, the classical default) or "ascendant".
    `use_vedha` applies the (flagged, disputed) obstruction rules — only when the
    reference is the Moon, as Vedha is classically Moon-based. `use_ashtakavarga`
    folds in each planet's transit strength (bindus in the transited sign in its
    own natal BAV); this requires a COMPLETE natal chart (all seven classical
    grahas + Lagna) and hard-fails via the ashtakavarga engine otherwise, never
    fabricating a position. Returns:

        {
          "conventions": {...},                       # includes verification caveats
          "reference":   {"kind": "moon"|"ascendant", "sign": 1..12},
          "transits":    [ {planet, transit_sign (1..12), house_from_reference,
                            favorable, vedha:{...}|None, ashtakavarga:{...}|None}, ...],
          "nodes":       [ {planet, transit_sign, house_from_reference} ],  # house only, no verdict
        }

    The favorable-house and Vedha verdicts are standard classical tables flagged
    pending stage-1 cross-check; Rahu/Ketu get a transit house but no verdict
    (disputed) — see gochara.conventions().
    """
    if reference == "moon":
        ref_body = next((p for p in natal_chart.planets if p.body_id == "moon"), None)
        if ref_body is None:
            raise ValueError("gochara reference 'moon' requires the Moon in the natal chart")
        ref_sign = _vm.sign_index(ref_body.sidereal_longitude)
    elif reference == "ascendant":
        ref_sign = _vm.sign_index(natal_chart.ascendant.sidereal_longitude)
    else:
        raise ValueError(f"reference must be 'moon' or 'ascendant', got {reference!r}")

    transit_sign_by_body = {
        p.body_id: _vm.sign_index(p.sidereal_longitude) for p in transit_chart.planets
    }

    natal_bhinna = None
    if use_ashtakavarga:
        natal_contributors = {_ashtakavarga.ASCENDANT: _vm.sign_index(natal_chart.ascendant.sidereal_longitude)}
        natal_contributors.update({
            p.body_id: _vm.sign_index(p.sidereal_longitude)
            for p in natal_chart.planets if p.body_id in _ashtakavarga.CLASSICAL_GRAHAS
        })
        natal_bhinna = _ashtakavarga.all_bhinna(natal_contributors)   # hard-fails if incomplete

    transits = []
    for planet in _gochara.GOCHARA_GRAHAS:
        if planet not in transit_sign_by_body:
            continue
        t_sign = transit_sign_by_body[planet]
        house = _gochara.transit_house(ref_sign, t_sign)
        entry = {
            "planet": planet,
            "transit_sign": t_sign + 1,
            "house_from_reference": house,
            "favorable": _gochara.is_favorable_house(planet, house),
            "vedha": None,
            "ashtakavarga": None,
        }
        if use_vedha and reference == "moon":
            entry["vedha"] = _gochara.vedha_obstructed(planet, ref_sign, transit_sign_by_body)
        if natal_bhinna is not None:
            entry["ashtakavarga"] = _gochara.ashtakavarga_transit_strength(natal_bhinna[planet], t_sign)
        transits.append(entry)

    nodes = [
        {"planet": p.body_id, "transit_sign": _vm.sign_index(p.sidereal_longitude) + 1,
         "house_from_reference": _gochara.transit_house(ref_sign, _vm.sign_index(p.sidereal_longitude))}
        for p in transit_chart.planets if p.body_id in _gochara.NODES
    ]

    return {
        "conventions": _gochara.conventions(),
        "reference": {"kind": reference, "sign": ref_sign + 1},
        "transits": transits,
        "nodes": nodes,
    }


def shadbala(chart: StructuredChart) -> dict:
    """Compute Shadbala (six-fold strength) for the seven classical grahas.

    A PURE derivation from facts ALREADY in the chart — longitudes, houses,
    speed, and the birth instant — adding no astronomical data. Opt-in (not
    attached to StructuredChart). Each graha's strength is summed from the six
    sources (in virupas; 60 virupa = 1 rupa):

        Sthana (positional), Dig (directional), Kala (temporal),
        Cheshta (motional, from REAL speed), Naisargika (fixed), Drik (aspectual).

    Integrity boundaries (see shadbala.conventions()):
      * Drik bala is NOT yet implemented (degree-based Sripati) → reported None,
        so every total is explicitly marked incomplete rather than faked.
      * Cheshta consumes the chart's real `speed_longitude`; Sun & Moon have no
        retrogression so their Cheshta is None (classically taken from
        Ayana/Paksha), again reported, never fabricated.
      * Kala's day/night split, weekday and hora lords are computed from CLOCK
        time and the civil date — documented APPROXIMATIONS (true values need
        apparent local time / sunrise) and flagged in `time_context`.

    Requires the Sun and Moon (Paksha/Kala) and a house for each graha; hard-fails
    rather than inventing a missing position. Returns:

        {
          "conventions": {...},
          "time_context": {weekday_lord, hora_lord, is_daytime, day_night_portion, approximation},
          "grahas": [ {planet, sthana:{...}, dig_bala, kala:{...}, cheshta_bala,
                       naisargika_bala, drik_bala, total:{total_virupas, total_rupas,
                       sources_included, sources_omitted, complete}}, ... ],
          "ranking": [ {planet, total_virupas, total_rupas}, ... ],   # strongest first
          "missing": [graha, ...],                                    # absent classical grahas
          "excluded": {"bodies": [...], "reason": "..."},             # nodes
        }
    """
    asc_lon = chart.ascendant.sidereal_longitude
    planets_by_id = {p.body_id: p for p in chart.planets}
    sun = planets_by_id.get("sun")
    moon = planets_by_id.get("moon")
    if sun is None or moon is None:
        raise ValueError(
            "shadbala requires the Sun and Moon (Paksha/Kala bala) — refusing to "
            "fabricate positions for a chart that lacks them"
        )
    sun_lon = sun.sidereal_longitude
    moon_lon = moon.sidereal_longitude

    # --- time-based Kala inputs (documented approximations, flagged) --------- #
    b = chart.birth
    hours = float(b["hour"]) + float(b["minute"]) / 60.0 + float(b["second"]) / 3600.0
    is_day = 6.0 <= hours < 18.0
    if is_day:
        portion = min(int((hours - 6.0) / 4.0), 2)
    else:
        since = (hours - 18.0) % 24.0
        portion = min(int(since / 4.0), 2)
    weekday_monday0 = date(int(b["year"]), int(b["month"]), int(b["day"])).weekday()
    weekday_lord = _shadbala.weekday_of(weekday_monday0)
    hora_lord = _shadbala.hora_lord(weekday_monday0, hours)

    grahas = []
    for gid in _shadbala.SHADBALA_GRAHAS:
        p = planets_by_id.get(gid)
        if p is None:
            continue
        if p.house is None:
            raise ValueError(
                f"shadbala needs the house of {gid!r}; the chart has none — "
                f"refusing to fabricate a house placement"
            )
        sthana = _shadbala.sthana_bala(gid, p.sidereal_longitude, p.house)
        dig = _shadbala.dig_bala_from_longitudes(gid, p.sidereal_longitude, asc_lon)
        kala = _shadbala.kala_bala(
            gid, sun_longitude=sun_lon, moon_longitude=moon_lon,
            hours_from_midnight=hours, is_daytime=is_day, portion=portion,
            weekday_lord_graha=weekday_lord, hora_lord_graha=hora_lord)
        cheshta = _shadbala.cheshta_bala(gid, p.speed_longitude)
        naisargika = _shadbala.naisargika_bala(gid)
        total = _shadbala.combine_shadbala({
            "sthana": sthana["total"], "dig": dig, "kala": kala["total"],
            "cheshta": cheshta, "naisargika": naisargika, "drik": None})
        grahas.append({
            "planet": gid,
            "sthana": sthana,
            "dig_bala": dig,
            "kala": kala,
            "cheshta_bala": cheshta,
            "naisargika_bala": naisargika,
            "drik_bala": None,
            "total": total,
        })

    missing = [g for g in _shadbala.SHADBALA_GRAHAS if g not in planets_by_id]
    excluded = sorted({p.body_id for p in chart.planets if p.body_id in _shadbala.NODES})
    ranking = sorted(grahas, key=lambda g: g["total"]["total_virupas"], reverse=True)

    return {
        "conventions": _shadbala.conventions(),
        "time_context": {
            "weekday_lord": weekday_lord,
            "hora_lord": hora_lord,
            "is_daytime": is_day,
            "day_night_portion": portion,
            "approximation": "clock-time day split 06:00–18:00; weekday from civil "
                             "midnight; equal 24 horas — apparent local time / "
                             "sunrise would refine these (see conventions)",
        },
        "grahas": grahas,
        "ranking": [
            {"planet": g["planet"],
             "total_virupas": g["total"]["total_virupas"],
             "total_rupas": g["total"]["total_rupas"]}
            for g in ranking
        ],
        "missing": missing,
        "excluded": {"bodies": excluded,
                     "reason": "Rahu/Ketu have no classical Shadbala scheme"},
    }


def yogas(chart: StructuredChart, *, mangal_include_second: bool = True,
          include_nodes_in_moon_yogas: bool = False) -> dict:
    """Detect classical yoga/dosha PATTERNS over a natal chart (structural
    presence only — never interpretation; see yogas.conventions()).

    A PURE derivation from facts ALREADY in the chart (sign placements, whole-
    sign houses, and the Rahu/Ketu longitudes) — it adds no astronomical data.
    Opt-in (not attached to StructuredChart).

    Honest tiers (see yogas.conventions()):
      * UNDISPUTED, asserted in the engine: kendra houses, the Pancha-Mahapurusha
        map, and sign lordship (derived from vedic_math.RASHIS).
      * CONVENTION-FLAGGED: the Mangal-dosha house set (`mangal_include_second`)
        and its reference body (all of lagna/moon/venus are reported), node
        inclusion in the Moon-based yogas (`include_nodes_in_moon_yogas`, default
        off), Kaal-Sarp validity, and the Adhi strictness (both readings given).
      * DEFERRED, never faked: Raja/Dhana yogas, Neecha-Bhanga, Sade Sati.

    Requires the Moon (most yogas are Moon-referenced) and, for any present
    Mahapurusha graha, a house — hard-fails rather than inventing either. A yoga
    whose required graha is absent is reported as {"present": None, "reason": …},
    never silently false. Returns:

        {
          "conventions": {...},
          "positions": {body: {"sign": 1..12, "house": 1..12|None}},
          "yogas": {pancha_mahapurusha, gaja_kesari, budha_aditya, chandra_mangala,
                    sunapha, anapha, durudhara, adhi, parivartana},
          "doshas": {mangal, kaal_sarp, kemadruma},
          "summary": {"yogas_present": [...], "doshas_present": [...]},
          "missing": [absent classical grahas],
          "deferred": [ {name, reason}, ... ],
        }
    """
    asc_lon = chart.ascendant.sidereal_longitude
    asc_sign = _vm.sign_index(asc_lon)
    planets_by_id = {p.body_id: p for p in chart.planets}

    moon = planets_by_id.get("moon")
    if moon is None:
        raise ValueError(
            "yogas requires the Moon (most classical yogas are Moon-referenced) "
            "— refusing to fabricate a position for a chart that lacks it"
        )
    moon_sign = _vm.sign_index(moon.sidereal_longitude)

    classical_signs: dict = {}
    classical_lons: dict = {}
    for gid in _yogas.CLASSICAL_GRAHAS:
        p = planets_by_id.get(gid)
        if p is not None:
            classical_signs[gid] = _vm.sign_index(p.sidereal_longitude)
            classical_lons[gid] = p.sidereal_longitude
    missing = [g for g in _yogas.CLASSICAL_GRAHAS if g not in classical_signs]

    # Sign map that also carries the nodes (for the optional Moon-yoga variant).
    all_signs = dict(classical_signs)
    for node in _yogas.NODES:
        p = planets_by_id.get(node)
        if p is not None:
            all_signs[node] = _vm.sign_index(p.sidereal_longitude)

    # positions echo (transparency)
    positions = {"ascendant": {"sign": asc_sign + 1, "house": 1}}
    for p in chart.planets:
        positions[p.body_id] = {"sign": _vm.sign_index(p.sidereal_longitude) + 1,
                                "house": p.house}

    # --- Pancha Mahapurusha (needs house from Lagna) ------------------------ #
    mahapurusha_findings = []
    for pl in _yogas.MAHAPURUSHA_NAMES:
        p = planets_by_id.get(pl)
        if p is None:
            continue
        if p.house is None:
            raise ValueError(
                f"yogas needs the house of {pl!r} for the Pancha-Mahapurusha "
                f"check; the chart has none — refusing to fabricate a house "
                f"placement"
            )
        finding = _yogas.mahapurusha_yoga(pl, classical_signs[pl], p.house)
        if finding is not None:
            mahapurusha_findings.append(finding)

    # --- two-body yogas (guarded on presence) ------------------------------- #
    def _needs(*bodies):
        return {"present": None,
                "reason": "requires " + ", ".join(bodies)}

    gaja = (_yogas.gaja_kesari(moon_sign, classical_signs["jupiter"])
            if "jupiter" in classical_signs else _needs("jupiter"))
    budha = (_yogas.budha_aditya(classical_signs["sun"], classical_signs["mercury"])
             if "sun" in classical_signs and "mercury" in classical_signs
             else _needs("sun", "mercury"))
    chandra_m = (_yogas.chandra_mangala(moon_sign, classical_signs["mars"])
                 if "mars" in classical_signs else _needs("mars"))

    # --- Moon-based & Adhi & parivartana ------------------------------------ #
    moon_yoga = _yogas.moon_associations(
        moon_sign, all_signs, include_nodes=include_nodes_in_moon_yogas)
    adhi = _yogas.adhi_yoga(moon_sign, classical_signs)
    parivartana = _yogas.parivartana_pairs(classical_signs)

    # --- doshas ------------------------------------------------------------- #
    reference_signs = {"ascendant": asc_sign, "moon": moon_sign}
    if "venus" in classical_signs:
        reference_signs["venus"] = classical_signs["venus"]

    mangal = (_yogas.mangal_dosha(classical_signs["mars"], reference_signs,
                                  include_second=mangal_include_second)
              if "mars" in classical_signs else _needs("mars"))

    rahu = planets_by_id.get("rahu")
    ketu = planets_by_id.get("ketu")
    if rahu is not None and ketu is not None and not missing:
        kaal = _yogas.kaal_sarp(rahu.sidereal_longitude,
                                ketu.sidereal_longitude, classical_lons)
    else:
        need = []
        if rahu is None:
            need.append("rahu")
        if ketu is None:
            need.append("ketu")
        if missing:
            need.append("classical:" + ",".join(missing))
        kaal = {"present": None, "determinable": False,
                "reason": "requires " + ", ".join(need)}

    kemadruma = moon_yoga["kemadruma"]

    # --- present-summary (convenience for CLI / quick scan) ----------------- #
    yogas_present = [f["yoga"] for f in mahapurusha_findings]
    if gaja.get("present"):
        yogas_present.append("Gaja-Kesari")
    if budha.get("present"):
        yogas_present.append("Budha-Aditya")
    if chandra_m.get("present"):
        yogas_present.append("Chandra-Mangala")
    if moon_yoga["durudhara"]["present"]:
        yogas_present.append("Durudhara")
    else:
        if moon_yoga["sunapha"]["present"]:
            yogas_present.append("Sunapha")
        if moon_yoga["anapha"]["present"]:
            yogas_present.append("Anapha")
    if adhi["present_strict"]:
        yogas_present.append("Adhi")
    elif adhi["present_lenient"]:
        yogas_present.append("Adhi (partial)")
    if parivartana:
        yogas_present.append("Parivartana")

    doshas_present = []
    if isinstance(mangal, dict) and mangal.get("per_reference"):
        manglik_refs = [ref for ref, v in mangal["per_reference"].items()
                        if v["manglik"]]
        if manglik_refs:
            doshas_present.append("Manglik (" + ", ".join(manglik_refs) + ")")
    if kaal.get("present"):
        doshas_present.append("Kaal-Sarp")
    if kemadruma["present"]:
        doshas_present.append("Kemadruma")

    return {
        "conventions": _yogas.conventions(),
        "positions": positions,
        "yogas": {
            "pancha_mahapurusha": {
                "present": [f["yoga"] for f in mahapurusha_findings],
                "detail": mahapurusha_findings,
            },
            "gaja_kesari": gaja,
            "budha_aditya": budha,
            "chandra_mangala": chandra_m,
            "sunapha": moon_yoga["sunapha"],
            "anapha": moon_yoga["anapha"],
            "durudhara": moon_yoga["durudhara"],
            "adhi": adhi,
            "parivartana": parivartana,
        },
        "doshas": {
            "mangal": mangal,
            "kaal_sarp": kaal,
            "kemadruma": kemadruma,
        },
        "summary": {"yogas_present": yogas_present,
                    "doshas_present": doshas_present},
        "missing": missing,
        "deferred": _yogas.conventions()["deferred"],
    }


def full_report(
    chart: StructuredChart,
    *,
    transit_chart: Optional[StructuredChart] = None,
    include=None,
    vargas=None,
    node_aspects: str = _aspects.DEFAULT_NODE_ASPECTS,
    mangal_include_second: bool = True,
    include_nodes_in_moon_yogas: bool = False,
    gochara_reference: str = "moon",
) -> dict:
    """Compose the deterministic engines over one chart into a single document.

    This is the deterministic CAPSTONE: it runs every applicable derived engine
    (divisional charts, aspects, dignities, ashtakavarga, shadbala, yogas, and —
    when a `transit_chart` is supplied — gochara) over the SAME natal chart and
    returns one structured report. It is the exact input contract the reviewed
    rule engine and the AI interpretation layer (Phase 4) will consume.

    INTEGRITY: this adds NO new astronomical data and NO interpretation. It only
    calls the already-built engines and collects their outputs plus their OWN
    verification status verbatim (see the aggregated 'verification' block and
    report.conventions()). A section whose engine cannot compute for this chart
    (e.g. Ashtakavarga/Shadbala/Yogas on a chart missing required grahas, or
    Gochara without a transit chart) degrades to
    ``{"available": False, "reason": ...}`` — it is never fabricated, and it does
    not abort the rest of the report.

    Parameters mirror the individual service calls:
      * `include`  — optional subset of report.DERIVED_SECTIONS
                     (vargas, aspects, dignities, ashtakavarga, shadbala, yogas,
                     gochara); default is all. Unknown names raise ValueError.
      * `transit_chart` — a second (current) chart; required for the gochara
                     section, ignored otherwise.
      * `vargas`   — optional subset of the Shodasavarga for the vargas section.
      * `node_aspects`, `mangal_include_second`, `include_nodes_in_moon_yogas`,
        `gochara_reference` — passed through to the respective engines.

    Returns::

        {
          "report_version": int,
          "conventions":    {...},              # report.conventions()
          "chart":          {...},              # StructuredChart.to_dict()
          "sections":       {section: <engine output OR {available:False,...}>},
          "highlights":     [str, ...],         # factual restatements only
          "verification":   {...},              # aggregate_verification(...)
        }
    """
    if include is None:
        wanted = set(_report.DERIVED_SECTIONS)
    else:
        wanted = {str(s).lower() for s in include}
        unknown = wanted - set(_report.DERIVED_SECTIONS)
        if unknown:
            raise ValueError(
                "unknown report section(s): " + ", ".join(sorted(unknown))
                + "; expected a subset of " + ", ".join(_report.DERIVED_SECTIONS))

    sections: dict = {}

    def _run(key, fn):
        """Run a section builder if wanted; degrade (never abort) when the chart
        is too partial for that engine. Engines signal a missing input in one of
        two ways: an explicit ValueError hard-fail (e.g. a required graha absent)
        or a KeyError when a required chart field is missing (e.g. no birth time
        for Shadbala's Kala bala). Either way the section is reported as
        unavailable with a reason — the rest of the report still builds. Note a
        chart from `calculate_chart` is always complete, so in production these
        degradations only occur for deliberately partial charts."""
        if key not in wanted:
            return
        try:
            sections[key] = fn()
        except ValueError as exc:
            sections[key] = {"available": False, "reason": str(exc)}
        except KeyError as exc:
            sections[key] = {"available": False,
                             "reason": f"chart is missing required field {exc}"}

    _run("vargas", lambda: divisional_charts(chart, keys=vargas))
    _run("aspects", lambda: planetary_aspects(chart, node_aspects=node_aspects))
    _run("dignities", lambda: planetary_dignities(chart))
    _run("ashtakavarga", lambda: ashtakavarga_charts(chart))
    _run("shadbala", lambda: shadbala(chart))
    _run("yogas", lambda: yogas(
        chart, mangal_include_second=mangal_include_second,
        include_nodes_in_moon_yogas=include_nodes_in_moon_yogas))

    # Gochara is the only section needing a second chart; report honestly when
    # it is requested but no transit chart was supplied.
    if "gochara" in wanted:
        if transit_chart is None:
            sections["gochara"] = {
                "available": False,
                "reason": "requires a transit_chart (none provided)",
            }
        else:
            _run("gochara", lambda: gochara_transits(
                chart, transit_chart, reference=gochara_reference))

    # Collect conventions from each section that actually produced output, in the
    # canonical order, for the aggregated integrity block. Degraded sections
    # carry no conventions and are therefore excluded — the verification block
    # only ever reflects layers that truly ran.
    section_conv: dict = {}
    for key in _report.DERIVED_SECTIONS:
        sec = sections.get(key)
        if isinstance(sec, dict) and isinstance(sec.get("conventions"), dict):
            section_conv[key] = sec["conventions"]

    chart_dict = chart.to_dict()
    return {
        "report_version": _report.REPORT_VERSION,
        "conventions": _report.conventions(),
        "chart": chart_dict,
        "sections": sections,
        "highlights": _report.build_highlights(chart_dict, sections),
        "verification": _report.aggregate_verification(section_conv),
    }


def compatibility_report(boy_chart: StructuredChart, girl_chart: StructuredChart) -> dict:
    """Generates the 36-point Ashtakoota compatibility report from two natal charts."""
    from .compatibility import calculate_ashtakoota
    boy_moon = boy_chart.longitude("moon")
    girl_moon = girl_chart.longitude("moon")
    return calculate_ashtakoota(boy_moon, girl_moon)
