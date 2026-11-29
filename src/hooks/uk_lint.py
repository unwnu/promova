"""Language marking for the promova hooks.

The hook classifies each paragraph (a run of non-blank lines outside fenced code) as English,
Ukrainian, or Cyrillic without Ukrainian markers. The English linter gets the text with the non-English
paragraphs blanked in place, so it never sees Ukrainian text and its line numbers stay
right. The glossary search gets the text with everything except the paragraphs of its language
blanked (lang_text).
"""
import re

EN, UK, CYR = "en", "uk", "cyr"
CYRILLIC_SHARE = 0.30
FENCE = re.compile(r"^ {0,3}(`{3,}(?![^\n]*`)|~{3,})")  # as FENCED in ste_lint.py: "```npm ci``` text" is no fence
UK_MARKERS = re.compile(r"[іїєґІЇЄҐ]|(?<=[^\W\d_])['’ʼ](?=[^\W\d_])")
# Inline code, URLs and paths are not prose: their letters do not count toward the language.
NOT_PROSE = re.compile(
    r"`[^`\n]*`"  # inline code
    r"|https?://\S+"  # URLs
    r"|(?<![\w/.~])(?:~|\.{1,2})?/?[\w.@+-]+(?:/[\w.@+-]*)+"  # paths with a slash: /a/b, docs/a.md, ./a.md, ~/a
    r"|(?<![\w.])[\w-]+\.[A-Za-z][A-Za-z0-9]{0,4}(?![\w.])"  # file names with a Latin extension: таска.md
)
# Quoted strings, the same as QUOTED in src/lint/ste_lint.py. A quote in another language does not decide the
# language of a paragraph.
QUOTED = re.compile(r"«[^»\n]*»|“[^”\n]*”|(?<!\w)\"[^\"\n]*\"")


def classify(paragraph):
    """Return EN, UK or CYR for one paragraph of prose."""
    prose = NOT_PROSE.sub(" ", paragraph)
    unquoted = QUOTED.sub(" ", prose)
    if any(c.isalpha() for c in unquoted):  # a paragraph that is only a quote keeps the quote
        prose = unquoted
    letters = [c for c in prose if c.isalpha()]
    if not letters:
        return EN
    cyrillic = sum(1 for c in letters if "Ѐ" <= c <= "ӿ")
    if cyrillic / len(letters) < CYRILLIC_SHARE:
        return EN
    return UK if UK_MARKERS.search(prose) else CYR


def blocks(text):
    """Yield (kind, lines) in order. kind is 'code', 'blank' or 'prose'. Lines keep their newlines.

    A fence without a closing fence opens no code block: its line is prose, as for strip_code in ste_lint.py.
    """
    lines = text.splitlines(keepends=True)
    i = 0
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        end = fence and next((j for j in range(i + 1, len(lines)) if lines[j].lstrip(" ").startswith(fence.group(1))), None)
        if end:
            yield "code", lines[i:end + 1]
            i = end + 1
        elif not line.strip():
            yield "blank", [line]
            i += 1
        else:
            j = i + 1
            while j < len(lines) and lines[j].strip() and not FENCE.match(lines[j]):
                j += 1
            yield "prose", lines[i:j]
            i = j


def blank(lines):
    """The same number of line breaks, with no text."""
    return "".join("\n" if line.endswith("\n") else "" for line in lines)


def english_text(text):
    """Text for the English linter: non-English paragraphs blanked in place, code fences kept.

    A text without non-English paragraphs comes back unchanged, so the English output stays byte-identical.
    """
    out, changed = [], False
    for kind, lines in blocks(text):
        if kind == "prose" and classify("".join(lines)) != EN:
            out.append(blank(lines))
            changed = True
        else:
            out.append("".join(lines))
    return "".join(out) if changed else text


# --- glossary search -------------------------------------------------------------------------

# A letter or digit continues a word. So does an apostrophe or hyphen between two letters
# («об'єкт», «таска-тест»), so a glossary entry never matches part of such a word.
LETTER = r"[^\W_]"
JOINER = r"['’ʼ-]"


def lang_text(text, lang):
    """Text where only the prose paragraphs of `lang` stay. Everything else, code included, is blanked.

    For Ukrainian, a Cyrillic paragraph without Ukrainian markers stays too: a short Ukrainian sentence,
    «Файл видалено.», has none of і, ї, є, ґ or an apostrophe.
    """
    kinds = (UK, CYR) if lang == UK else (lang,)
    out = []
    for kind, lines in blocks(text):
        keep = kind == "prose" and classify("".join(lines)) in kinds
        out.append("".join(lines) if keep or kind == "blank" else blank(lines))
    return "".join(out)


def word_pattern(entry):
    """Regex for a glossary entry: a whole word or phrase, or a stem when it ends with `*`."""
    stem = entry.endswith("*")
    words = entry.rstrip("*").strip().split()
    body = r"\s+".join(re.escape(w) for w in words)
    tail = r"[^\W_]*" if stem else ""
    before = rf"(?<!{LETTER})(?<!{LETTER}{JOINER})"
    after = rf"(?!{LETTER})(?!{JOINER}{LETTER})"
    return re.compile(rf"{before}(?:{body}){tail}{after}", re.IGNORECASE)


def protected_spans(text, terms):
    spans = [m.span() for rx in (NOT_PROSE, QUOTED) for m in rx.finditer(text)]
    for term in terms:
        spans += [m.span() for m in word_pattern(term).finditer(text)]
    return spans


def match_terms(text, lang, replacements, terms=()):
    """Glossary hits in the `lang` paragraphs of `text`, outside protected spans.

    replacements: rows with keys avoid, write, context. terms: the protected term strings of `lang`.
    Returns dicts with line, found, write and context, in text order.
    """
    body = lang_text(text, lang)
    spans = protected_spans(body, terms)
    hits = []
    for row in replacements:
        for m in word_pattern(row["avoid"]).finditer(body):
            if any(m.start() < b and a < m.end() for a, b in spans):
                continue
            hits.append({"pos": m.start(), "line": body.count("\n", 0, m.start()) + 1,
                         "found": m.group(0), "write": row["write"], "context": row.get("context", "")})
    hits.sort(key=lambda h: h["pos"])
    return [{k: v for k, v in h.items() if k != "pos"} for h in hits]
