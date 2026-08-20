/**
 * Internal helpers that reproduce the two Python builtins whose output leaks into
 * `report_contract.py`'s violation strings: `type(v).__name__` and `repr(v)`.
 *
 * The Python validator embeds these in its human-readable, path-tagged messages
 * (e.g. `expected int, got NoneType`, `missing required key 'section'`). To make
 * the TypeScript validator an EXACT mirror — so the cross-language agreement test
 * can assert identical violation strings, not merely "both rejected" — we render
 * JS runtime values using Python's naming and repr conventions.
 *
 * Scope note: this is faithful for every value shape the report envelope can
 * carry (null, bool, integer, string, array, object, and the occasional float).
 * One unavoidable ambiguity: JSON cannot distinguish `1` from `1.0`, so a JSON
 * number that is integer-valued is treated as Python `int`. The agreement
 * fixtures deliberately avoid float-valued integers (e.g. `2.0`) where that would
 * matter, and this is documented in test/agreement.ts.
 */

/** Mirror of Python `type(v).__name__` for JSON-shaped values. */
export function pyTypeName(v: unknown): string {
  if (v === null || v === undefined) return "NoneType";
  if (typeof v === "boolean") return "bool";
  if (typeof v === "number") return Number.isInteger(v) ? "int" : "float";
  if (typeof v === "string") return "str";
  if (Array.isArray(v)) return "list";
  if (typeof v === "object") return "dict";
  // Functions/symbols/bigint never appear in a parsed JSON report.
  return typeof v;
}

function reprString(s: string): string {
  // Python prefers single quotes, but switches to double quotes when the string
  // contains a single quote and no double quote. Backslash and the active quote
  // are escaped; the common control characters are rendered as escapes.
  const hasSingle = s.includes("'");
  const hasDouble = s.includes('"');
  const quote = hasSingle && !hasDouble ? '"' : "'";
  let out = "";
  for (const ch of s) {
    if (ch === "\\") out += "\\\\";
    else if (ch === quote) out += "\\" + quote;
    else if (ch === "\n") out += "\\n";
    else if (ch === "\r") out += "\\r";
    else if (ch === "\t") out += "\\t";
    else out += ch;
  }
  return quote + out + quote;
}

/** Mirror of Python `repr(v)` for JSON-shaped values. */
export function pyRepr(v: unknown): string {
  if (v === null || v === undefined) return "None";
  if (typeof v === "boolean") return v ? "True" : "False";
  if (typeof v === "number") return String(v);
  if (typeof v === "string") return reprString(v);
  if (Array.isArray(v)) return "[" + v.map(pyRepr).join(", ") + "]";
  if (typeof v === "object") {
    const entries = Object.entries(v as Record<string, unknown>).map(
      ([k, val]) => `${reprString(k)}: ${pyRepr(val)}`,
    );
    return "{" + entries.join(", ") + "}";
  }
  return String(v);
}

/** True iff `v` is an integer JSON number and NOT a boolean (Python `bool` is a
 * subclass of `int`, but a boolean is never an acceptable int in the contract). */
export function isIntLike(v: unknown): boolean {
  return typeof v === "number" && Number.isInteger(v);
}

/** True iff `v` is a plain (non-array, non-null) object. */
export function isPlainObject(v: unknown): v is Record<string, unknown> {
  return typeof v === "object" && v !== null && !Array.isArray(v);
}

/** Deep structural equality for JSON-shaped values (used by the `const` check). */
export function jsonEqual(a: unknown, b: unknown): boolean {
  if (a === b) return true;
  if (Array.isArray(a) && Array.isArray(b)) {
    if (a.length !== b.length) return false;
    return a.every((x, i) => jsonEqual(x, b[i]));
  }
  if (isPlainObject(a) && isPlainObject(b)) {
    const ak = Object.keys(a);
    const bk = Object.keys(b);
    if (ak.length !== bk.length) return false;
    return ak.every((k) => Object.prototype.hasOwnProperty.call(b, k) && jsonEqual(a[k], b[k]));
  }
  return false;
}
