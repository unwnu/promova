#!/usr/bin/env python3
"""The promova glossary: find, parse and merge the project and user files.

Two files:
  project  .claude/promova-glossary.md in the current directory
  user     <data-dir>/promova-glossary.md, where <data-dir> is the argument or $CLAUDE_PLUGIN_DATA
Both are merged. On a key conflict the project row wins. Configuration errors go to stderr.

    python3 glossary.py --merged [data-dir]       print the merged glossary for the skill
"""
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "src" / "hooks"))
import uk_lint  # noqa: E402

FILE = "promova-glossary.md"
LANGS = ("uk", "en")
# Section title: (key, column headers, field names, required fields). An `avoid` cell may end in * (a stem).
SECTIONS = {"терміни": ("terms", ("мова", "термін", "примітка"), ("lang", "term", "note"), ("term",)),
            "заміни": ("replacements", ("мова", "уникати", "писати", "контекст"), ("lang", "avoid", "write", "context"), ("avoid", "write"))}


def locate(cwd=None, data_dir=None):
    """(project path or None, user path or None). An empty file counts as absent."""
    cwd = pathlib.Path(cwd or os.getcwd())
    data_dir = data_dir if data_dir is not None else os.environ.get("CLAUDE_PLUGIN_DATA", "")
    found = []
    for path in (cwd / ".claude" / FILE, pathlib.Path(data_dir) / FILE if data_dir else None):
        found.append(path if path is not None and path.is_file() and path.stat().st_size else None)
    return tuple(found)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(text, source="glossary"):
    """Parse one file. Returns ({"terms": [...], "replacements": [...]}, [error messages])."""
    out, errors, section = {"terms": [], "replacements": []}, [], None
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith("## "):
            section = SECTIONS.get(stripped[3:].strip().lower())
            continue
        if section is None or not stripped.startswith("|"):
            continue
        key, columns, fields, required = section
        row = cells(stripped)
        if [c.lower() for c in row] == list(columns) or set(stripped) <= set("|-: "):
            continue
        if len(row) != len(columns):
            errors.append(f"{source}:{n}: expected {len(columns)} columns, got {len(row)}")
            continue
        entry = dict(zip(fields, row))
        if entry["lang"] not in LANGS:
            errors.append(f"{source}:{n}: language must be uk or en, got {entry['lang']!r}")
            continue
        if not all(entry[f].rstrip("*") if f == "avoid" else entry[f] for f in required):
            errors.append(f"{source}:{n}: empty required cell")
            continue
        out[key].append(entry)
    return out, errors


def merge(user, project):
    """Merge parsed files. Keys: (lang, avoid) for replacements, (lang, term) for terms. Project wins."""
    merged = {}
    for key, field in (("terms", "term"), ("replacements", "avoid")):
        rows = {}
        for layer, data in (("user", user), ("project", project)):
            for row in (data or {}).get(key, []):
                rows[(row["lang"], row[field].lower())] = {**row, "level": layer}
        merged[key] = list(rows.values())
    return merged


def validate(merged):
    """Drop replacements whose `avoid` is a term of the same language. Returns (glossary, errors)."""
    terms = {(t["lang"], t["term"].lower()) for t in merged["terms"]}
    kept, errors = [], []
    for row in merged["replacements"]:
        if (row["lang"], row["avoid"].rstrip("*").lower()) in terms:
            errors.append(f"{row['level']}: replacement {row['avoid']!r} is also a term of {row['lang']}; row ignored")
        else:
            kept.append(row)
    return {"terms": merged["terms"], "replacements": kept}, errors


def load(cwd=None, data_dir=None):
    """Merged and validated glossary, the list of files used, and all configuration errors."""
    project, user = locate(cwd, data_dir)
    parsed, errors = {}, []
    for name, path in (("project", project), ("user", user)):
        if path is None:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError as e:
            errors.append(f"{path}: not UTF-8 text ({e.reason} at byte {e.start}); file ignored")
            continue
        parsed[name], errs = parse(text, str(path))
        errors += errs
    glossary, errs = validate(merge(parsed.get("user"), parsed.get("project")))
    return glossary, [p for p in (project, user) if p is not None], errors + errs


def find(text, glossary):
    """Glossary hits in a document, per language, in text order."""
    hits = []
    for lang in LANGS:
        rows = [r for r in glossary["replacements"] if r["lang"] == lang]
        if rows:
            terms = [t["term"] for t in glossary["terms"] if t["lang"] == lang]
            hits += uk_lint.match_terms(text, lang, rows, terms)
    return sorted(hits, key=lambda h: h["line"])


def render(glossary, files):
    lines = ["# promova glossary (merged: a project row overrides a user row with the same key)", ""]
    lines += [f"Source: {p}" for p in files] + ["", "## Терміни", "", "| мова | термін | примітка | рівень |", "|---|---|---|---|"]
    lines += [f"| {t['lang']} | {t['term']} | {t['note']} | {t['level']} |" for t in glossary["terms"]]
    lines += ["", "## Заміни", "", "| мова | уникати | писати | контекст | рівень |", "|---|---|---|---|---|"]
    lines += [f"| {r['lang']} | {r['avoid']} | {r['write']} | {r['context']} | {r['level']} |" for r in glossary["replacements"]]
    lines += ["", "Apply a replacement only to paragraphs in its language and only where its context fits. "
              "Never change code, commands, paths, quotes or the terms above."]
    return "\n".join(lines) + "\n"


def main(argv):
    if not argv or argv[0] != "--merged":
        print("usage: glossary.py --merged [data-dir]", file=sys.stderr)
        return 2
    data_dir = argv[1] if len(argv) > 1 else None
    glossary, files, errors = load(data_dir=data_dir)
    for e in errors:
        print(f"promova glossary: {e}", file=sys.stderr)
    if not files:
        print("No glossary found.")
        return 0
    sys.stdout.write(render(glossary, files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
