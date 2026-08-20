"""
Zero-dependency `.env` loader for the Astrova ephemeris command-line tools.

This is deliberately kept OUT of the pure config layer. `config.py` reads only
real process environment variables and performs no filesystem I/O, so it stays
trivially testable and side-effect-free. The command-line *composition roots*
(verify / inspect / generate_fixtures) call `load_dotenv()` at startup so a
`.env` file is honored during development without the user having to export
variables by hand.

Precedence follows the usual convention: variables already present in the real
environment WIN and are never overwritten by the file (unless override=True).

No third-party dependency (does not require `python-dotenv`). Windows paths with
backslashes and spaces are preserved verbatim; surrounding quotes are stripped.
"""
from __future__ import annotations

import os
from typing import Dict, Optional

# Service root = parent of this package directory = services/ephemeris/
_SERVICE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_DEFAULT_ENV = os.path.join(_SERVICE_ROOT, ".env")


def _strip_quotes(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def parse_env_file(path: str) -> Dict[str, str]:
    """Parse KEY=VALUE lines. Ignores blanks, `#` comments and a leading
    `export `. Does not process escape sequences, so Windows paths survive."""
    out: Dict[str, str] = {}
    # utf-8-sig tolerates a BOM written by some Windows editors.
    with open(path, encoding="utf-8-sig") as fh:
        for raw in fh:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if line[:7].lower() == "export ":
                line = line[7:].lstrip()
            if "=" not in line:
                continue
            key, _, val = line.partition("=")
            key = key.strip()
            if not key:
                continue
            out[key] = _strip_quotes(val)
    return out


def find_dotenv(path: Optional[str] = None) -> Optional[str]:
    """Return the first existing .env path, or None. Search order when `path`
    is None: $ASTROVA_ENV_FILE, then ./.env (cwd), then <service root>/.env."""
    candidates = []
    if path:
        candidates.append(path)
    else:
        override_path = os.environ.get("ASTROVA_ENV_FILE")
        if override_path:
            candidates.append(override_path)
        candidates.append(os.path.join(os.getcwd(), ".env"))
        candidates.append(_DEFAULT_ENV)
    return next((p for p in candidates if p and os.path.isfile(p)), None)


def load_dotenv(path: Optional[str] = None, *, override: bool = False) -> Optional[str]:
    """Load a `.env` file into os.environ and return the path used (or None if
    no file was found). Existing environment variables are not overwritten
    unless override=True. Never raises if the file is absent — `.env` is
    optional."""
    chosen = find_dotenv(path)
    if not chosen:
        return None
    for key, value in parse_env_file(chosen).items():
        if override or key not in os.environ:
            os.environ[key] = value
    return chosen
