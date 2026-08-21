#!/usr/bin/env python3
"""
Astrova offline place dataset generator.

Merges the curated India + world tables, VALIDATES every row (IANA timezone must
resolve via the stdlib zoneinfo db; coordinates must be in range; India rows must
fall inside the subcontinent box), dedupes, sorts deterministically, and emits a
compact TypeScript module at apps/mobile/src/data/places.ts.

Fully offline: no network, no third-party deps. Run with plain python3.

This script is the source of truth for the dataset and is committed under
apps/mobile/scripts/ so the data can be regenerated reproducibly.
"""
from __future__ import annotations
import os, sys, re, unicodedata
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data_india, data_world

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "data", "places.ts")

# India bounding box (generous — includes the far NE, Lakshadweep, A&N is excluded
# intentionally as we have no islands here). lat 6..37 N, lng 68..98 E.
IN_LAT = (6.0, 37.5)
IN_LNG = (68.0, 97.5)

errors: list[str] = []
rows = []  # normalized dicts

def slugify(*parts: str) -> str:
    s = "-".join(p for p in parts if p)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()
    return s

def fold(s: str) -> str:
    """Diacritics-folded, lowercased — matches the search normalizer."""
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.lower().strip()

def check_tz(tz: str, where: str) -> None:
    try:
        ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError, Exception) as e:
        errors.append(f"{where}: timezone {tz!r} does not resolve ({e})")

def add(name, admin, country, cc, lat, lng, tz, pop, aliases, *, india=False):
    where = f"{name}/{admin or '-'}/{country}"
    if not name or not name.strip():
        errors.append(f"{where}: empty name"); return
    if not (-90.0 <= lat <= 90.0):
        errors.append(f"{where}: lat {lat} out of range"); return
    if not (-180.0 <= lng <= 180.0):
        errors.append(f"{where}: lng {lng} out of range"); return
    if india:
        if not (IN_LAT[0] <= lat <= IN_LAT[1]):
            errors.append(f"{where}: India lat {lat} outside {IN_LAT}"); return
        if not (IN_LNG[0] <= lng <= IN_LNG[1]):
            errors.append(f"{where}: India lng {lng} outside {IN_LNG}"); return
    check_tz(tz, where)
    if not re.fullmatch(r"[A-Z]{2}", cc):
        errors.append(f"{where}: bad country code {cc!r}"); return
    if not isinstance(pop, (int, float)) or pop < 0:
        errors.append(f"{where}: bad population {pop!r}"); return
    al = sorted({fold(a) for a in aliases if a and a.strip()})
    rows.append({
        "id": slugify(name, admin, cc),
        "name": name.strip(),
        "admin": (admin or "").strip(),
        "country": country.strip(),
        "cc": cc,
        "lat": round(float(lat), 4),
        "lng": round(float(lng), 4),
        "tz": tz,
        "pop": int(pop),
        "aliases": al,
    })

# India rows: (name, admin, lat, lng, pop_thousands, aliases)
for r in data_india.INDIA:
    name, admin, lat, lng, pop, aliases = r
    add(name, admin, "India", "IN", lat, lng, "Asia/Kolkata", pop, aliases, india=True)

# World rows: (name, admin, country, cc, lat, lng, tz, pop_thousands, aliases)
for r in data_world.WORLD:
    name, admin, country, cc, lat, lng, tz, pop, aliases = r
    add(name, admin, country, cc, lat, lng, tz, pop, aliases)

# Dedupe on id; on collision keep the larger population and merge aliases.
by_id: dict[str, dict] = {}
for row in rows:
    ex = by_id.get(row["id"])
    if ex is None:
        by_id[row["id"]] = row
    else:
        merged = dict(ex if ex["pop"] >= row["pop"] else row)
        merged["aliases"] = sorted(set(ex["aliases"]) | set(row["aliases"]))
        by_id[row["id"]] = merged
        # not an error — just note it
        sys.stderr.write(f"note: merged duplicate id {row['id']!r}\n")

final = list(by_id.values())

# Deterministic sort: India first (primary audience), then by population desc, then name.
final.sort(key=lambda r: (r["country"] != "India", -r["pop"], fold(r["name"])))

if errors:
    sys.stderr.write("VALIDATION FAILED:\n" + "\n".join(f"  - {e}" for e in errors) + "\n")
    sys.exit(1)

# --- Emit TypeScript ---
def ts_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

def ts_aliases(al: list[str]) -> str:
    if not al:
        return "[]"
    return "[" + ",".join(ts_str(a) for a in al) + "]"

lines = []
lines.append("/**")
lines.append(" * Astrova offline place dataset — AUTO-GENERATED. Do not edit by hand.")
lines.append(" *")
lines.append(" * Regenerate with: python3 apps/mobile/scripts/gen_places.py")
lines.append(" *")
lines.append(" * Every timezone here is a canonical IANA id validated against the Python")
lines.append(" * stdlib zoneinfo database at generation time; coordinates are city-center")
lines.append(" * (the standard astrology convention when an exact birth coordinate is")
lines.append(" * unknown). This lets the app derive latitude / longitude / timezone from a")
lines.append(" * place name with zero network access.")
lines.append(" */")
lines.append("")
lines.append("export interface Place {")
lines.append("  /** Stable slug id (name-admin-cc). */")
lines.append("  readonly id: string;")
lines.append("  /** Display name. */")
lines.append("  readonly name: string;")
lines.append("  /** State / region, or '' when not applicable. */")
lines.append("  readonly admin: string;")
lines.append("  /** Country display name. */")
lines.append("  readonly country: string;")
lines.append("  /** ISO-3166-1 alpha-2 country code. */")
lines.append("  readonly cc: string;")
lines.append("  /** Latitude in decimal degrees (city center). */")
lines.append("  readonly lat: number;")
lines.append("  /** Longitude in decimal degrees (city center). */")
lines.append("  readonly lng: number;")
lines.append("  /** Canonical IANA timezone id. */")
lines.append("  readonly tz: string;")
lines.append("  /** Population in thousands — used only to rank search results. */")
lines.append("  readonly pop: number;")
lines.append("  /** Diacritics-folded, lowercased alternate names for matching. */")
lines.append("  readonly aliases: readonly string[];")
lines.append("}")
lines.append("")
lines.append(f"/** {len(final)} curated places. India first, then by population. */")
lines.append("export const PLACES: readonly Place[] = [")
for r in final:
    lines.append(
        "  {"
        f"id:{ts_str(r['id'])},"
        f"name:{ts_str(r['name'])},"
        f"admin:{ts_str(r['admin'])},"
        f"country:{ts_str(r['country'])},"
        f"cc:{ts_str(r['cc'])},"
        f"lat:{r['lat']},"
        f"lng:{r['lng']},"
        f"tz:{ts_str(r['tz'])},"
        f"pop:{r['pop']},"
        f"aliases:{ts_aliases(r['aliases'])}"
        "},"
    )
lines.append("];")
lines.append("")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
with open(OUT, "w", encoding="utf-8") as f:
    f.write("\n".join(lines))

print(f"OK: wrote {len(final)} places to places.ts")
print(f"   India: {sum(1 for r in final if r['country']=='India')}  World: {sum(1 for r in final if r['country']!='India')}")
