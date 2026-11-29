#!/usr/bin/env python3
"""Advisory writing checks for Claude Code hooks. Never blocks.

PostToolUse (Write|Edit on a .md file): lint the English paragraphs with
src/lint/ste_lint.py and look for bold text (`**…**`) in the paragraphs and
table cells of any language. Code spans, quoted strings, headings, ``` and ~~~
blocks are skipped. An indented code block, a comment and YAML front matter
are not. A code span split across lines is not skipped either: a
code span ends at the end of its line. When there are hits, print one list
sorted by line number, with the category and the offending text of each hit
(capped at MAX_HOOK_HITS), to stderr and exit 2 so the model sees it. The message tells the model to load
the promova skill if it is not loaded, so the hook also triggers the skill.
Line numbers are the line numbers of the file.

Exit 2 on PostToolUse is advisory: the tool already ran. Agent-internal
Markdown, such as memory files under the Claude configuration directory, is
skipped. The writing rules do not govern it, and a summary of its violations
only spends tokens. Set PROMOVA_LINT_EXCLUDE to skip more paths.
EVAL_PROMOVA_HOOKS=0 turns the hook off. An approved glossary term comes
before the word swaps: a hit whose text is a term of the project or user
glossary, or that lies inside an occurrence of such a term (`leverage` in
`leverage ratio`), is not reported.

A file without violations goes to the glossary channel instead: when a project or
user glossary exists and the file uses a word that a glossary row replaces, the
hook prints the hits as additionalContext and exits 0. It never demands a fix,
and a glossary configuration error stays silent.

Stop: read `last_assistant_message`, check the reply register, and return a
systemMessage only when the reply breaks it: headers, bold, list items,
em-dashes in English paragraphs (outside quoted strings), slop words, and
filler openers or closers. A slop word that is an approved glossary term, or lies
inside one, does not count. A CHECK report is a numbered list: its numbered
items do not count. A reply is a CHECK report when one numbered item starts
with a rule id and a comma, a colon or a quote; when one starts with a U id and
a period; when two start with a rule id; or when one names a finding without a
rule id.
With --to-model, Stop prints the same findings as additionalContext instead.
plugin.json runs this form as an async hook: Claude Code gives its output to
the model on the next turn, and the turn does not continue. The synchronous
hook keeps the systemMessage, which only the user sees.
Always exit 0, so the session never loops.
"""
import fnmatch
import json
import os
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(ROOT / "src" / "lint"))
sys.path.insert(0, str(ROOT / "scripts"))
sys.path.insert(0, str(HERE))

import uk_lint  # noqa: E402

MAX_HOOK_HITS = 12
CLAUDE_DIR = ".claude"
OPENERS = re.compile(r"^\s*(certainly|great question|you're absolutely right|sure[,!]|absolutely[,!])", re.I)
CLOSERS = re.compile(r"(i hope this helps|let me know if|feel free to)", re.I)
UK_ID = r"US?\d{1,2}"
RULE_ID = rf"(?:\d\.\d{{1,2}}|{UK_ID})(?![A-Za-z0-9]|\.\d)"
# A CHECK finding: a numbered item that starts with "Rule 3.6", "Правило U9", or a bare rule id that a CHECK
# item follows with a comma, a colon, a quote or "(S)": "3.6 (S),", "U3:", "**US1**,", or a U id with a period, as in
# the rows of uk/rules.md: "U1. Дієслово". A reply with one is a CHECK report. An ordinary item that starts with a
# number, "2.1 is old" or "U2 cable", is not.
CHECK_ITEM = re.compile(rf"^\s*\d+[.)]\s+(?:\*\*)?(?:(?:[Rr]ules?|[Пп]равил[оа])\s+{RULE_ID}"
                        rf"|{RULE_ID}(?:\s*(?:і|and)\s+{RULE_ID})*(?:\*\*)?\s*[,:;(«\"“]|{UK_ID}(?:\*\*)?\.\s)", re.M)
# A finding without a rule id names "a preference of this skill" (SKILL.md) or says «без номера». The Ukrainian phrase
# is the wording of observed replies, not of an instruction. A reply with one is a CHECK report, also when no item has
# a rule id.
NO_ID_ITEM = re.compile(r"^\s*\d+[.)]\s[^\n]*(?:preference of this skill|без номера)", re.M | re.I)
# A finding in the form of a rule row, "3.6 Active voice." or "3.6 – Active voice", starts with a bare rule id.
# Two of them make a CHECK report. One alone can be a version or a size, "2.5 GB of disk".
# ponytail: two items that start with a version, "1. 2.1 is old" and "2. 2.2 is new", also make a CHECK report.
ROW_ITEM = re.compile(rf"^\s*\d+[.)]\s+(?:\*\*)?{RULE_ID}(?:\*\*)?[\s.–—]", re.M)
# Bold in the source: no space just inside the markers, so "** b **" is not bold. The body of strip_code pads its
# placeholders with spaces, so the body is counted with lint.BOLD and only the source text uses this pattern.
SOURCE_BOLD = re.compile(r"\*\*(?=\S)[^*\n]*?(?<=\S)\*\*")
NUMBERED = re.compile(r"^\s*\d+[.)]\s", re.M)  # the numbered part of BULLET in ste_lint.py


def load_linter():
    try:
        import ste_lint  # noqa: WPS433
        return ste_lint
    except Exception:  # noqa: BLE001
        return None


def absolute(path, cwd=None):
    """Make the path absolute. The harness can send it relative to the session directory."""
    return pathlib.Path(cwd or ".", pathlib.Path(path).expanduser()).absolute()


def variants(path):
    """The path as written and the path with symlinks resolved. An exclusion matches either form.

    A symlink hides a directory name in both directions. `notes.md` can point into `.claude`,
    and `.claude` itself can point at a dotfiles repository. Both forms must miss for the
    file to reach the linter.
    """
    return {pathlib.Path(os.path.normpath(path)), path.resolve()}


def excluded(target):
    """True for agent-internal Markdown and for the paths the user excludes."""
    config_dirs = variants(absolute(os.environ.get("CLAUDE_CONFIG_DIR") or f"~/{CLAUDE_DIR}"))
    raw = os.environ.get("PROMOVA_LINT_EXCLUDE", "").split(os.pathsep)
    patterns = [os.path.expanduser(p) for p in raw if p]
    for form in variants(target):
        if CLAUDE_DIR in form.parts or any(form.is_relative_to(d) for d in config_dirs):
            return True
        if any(fnmatch.fnmatch(str(form), p) for p in patterns):
            return True
    return False


def post_tool_use(event):
    path = (event.get("tool_input") or {}).get("file_path") or ""
    if not path.endswith(".md"):
        return 0
    target = absolute(path, event.get("cwd"))
    if excluded(target):
        return 0
    lint = load_linter()
    if lint is None:
        return 0
    try:
        text = target.read_text(encoding="utf-8")
    except OSError:
        return 0
    english = uk_lint.english_text(text)
    glossary = load_glossary(event)
    kept = (approved(lint.lint_detail(english, "descriptive"), lint.strip_code(english), glossary)
            + bold_hits(text, lint.strip_code(text, links=True), lint))
    if not kept:
        return glossary_note(target, text, glossary)
    kept.sort(key=lambda h: h["line"])  # stable: the hits of one line keep their order
    lines = [f"promova: {target.name} has {len(kept)} violations."]
    for h in kept[:MAX_HOOK_HITS]:
        lines.append(f"  line {h['line']}, {h['category']}: {h['text']}")
    if len(kept) > MAX_HOOK_HITS:
        lines.append(f"  and {len(kept) - MAX_HOOK_HITS} more hit(s).")
    lines.append("If the promova skill is not loaded in this context, load it first.")
    lines.append("Fix these hits in the file you just wrote, then continue.")
    sys.stderr.write("\n".join(lines) + "\n")
    return 2


def bold_hits(text, body, lint):
    """Every `**…**` outside code, headings and quoted strings, in a paragraph or table cell of any language.

    body: lint.strip_code(text, links=True). The hit text is the span of the original line, not the placeholder
    (CODESPAN, QUOTED) that strip_code puts in the body.
    """
    by_line = {}
    for m in lint.BOLD.finditer(body):
        by_line.setdefault(body.count("\n", 0, m.start()) + 1, []).append(m.group(0))
    spans = original_spans(text, lint)
    hits = []
    for line, found in by_line.items():
        hits.extend({"category": "bold", "text": span, "line": line} for span in spans.get(line, [])[:len(found)])
    return hits


def original_spans(text, lint):
    """The `**…**` spans of the source by line number, with fences, code spans, quoted strings and URLs masked as strip_code does.

    The masks run in the order of strip_code: that order is the contract that keeps the two span lists aligned.
    """
    def mask(m):  # keep the offsets and the newlines. NUL is neither a space ("**`x`**" stays bold for SOURCE_BOLD)
        return re.sub(r"[^\n]", "\0", m.group(0))  # nor a word character (a quote after it still opens, as in strip_code)
    masked = lint.CODESPAN.sub(mask, re.sub(r"```.*?```", mask, lint.FENCED.sub(mask, text), flags=re.S))  # strip_fences
    masked = lint.URL.sub(mask, lint.LINK.sub(mask, lint.QUOTED.sub(mask, masked)))
    spans = {}
    for m in SOURCE_BOLD.finditer(masked):
        spans.setdefault(masked.count("\n", 0, m.start()) + 1, []).append(text[m.start():m.end()])
    return spans


def approved(hits, body, glossary):
    """The lint hits without those that an approved glossary term covers. body: the strip_code text of the hits.

    A hit is dropped when its text is a term, or when it lies inside an occurrence of a term on its line:
    `leverage` in `leverage ratio`. A sentence hit is longer than the term, so a term inside it keeps it.
    """
    terms = [t["term"] for t in glossary["terms"]] if glossary else []
    if not terms:
        return hits
    names = {t.lower() for t in terms}
    spans = [m.span() for t in terms for m in uk_lint.word_pattern(t).finditer(body)]
    starts = [0] + [i + 1 for i, c in enumerate(body) if c == "\n"]
    covered, kept = {}, []
    for h in hits:
        key = (h["category"], h["line"], h["text"].lower())
        if key not in covered:  # occurrences of this text on the line that a term covers
            a = starts[h["line"] - 1]
            b = starts[h["line"]] if h["line"] < len(starts) else len(body)
            covered[key] = sum(1 for m in re.finditer(re.escape(h["text"]), body[a:b], re.I)
                               if any(s <= a + m.start() and a + m.end() <= e for s, e in spans))
        if key[2] in names:
            continue
        if covered[key]:
            covered[key] -= 1
            continue
        kept.append(h)
    return kept


def load_glossary(event):
    """The merged project and user glossary, or None when there is none. Config errors stay silent.

    A glossary that fails to load is None too, so the STE hits stay as without a glossary.
    """
    try:
        import glossary as gl  # scripts/glossary.py
        glossary, files, _errors = gl.load(event.get("cwd") or os.getcwd())
    except Exception:  # noqa: BLE001
        return None
    return glossary if files else None


def glossary_note(target, text, glossary):
    """Advisory glossary channel: exit 0, additionalContext, no demand to fix."""
    if glossary is None:
        return 0
    import glossary as gl
    hits = gl.find(text, glossary)
    if not hits:
        return 0
    lines = [f"promova: {target.name} may have {len(hits)} glossary issue(s). Apply a row only where its context fits."]
    for h in hits[:MAX_HOOK_HITS]:
        ctx = f" (контекст: {h['context']})" if h["context"] else ""
        lines.append(f"  line {h['line']}, glossary: {h['found']} -> {h['write']}{ctx}")
    if len(hits) > MAX_HOOK_HITS:
        lines.append(f"  and {len(hits) - MAX_HOOK_HITS} more hit(s).")
    out = {"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "\n".join(lines)}}
    print(json.dumps(out, ensure_ascii=False))
    return 0


def stop(event, to_model=False):
    reply = event.get("last_assistant_message") or ""
    problems = []
    lint = load_linter()
    if lint is not None:
        # One view of the fences for every count: a quoted ``` pairs the same way for reader_check and the CHECK items.
        prose = lint.strip_fences(reply)
        unquoted = lint.QUOTED.sub(lint.quoted, prose)  # a quoted error or string stays as in the source
        c = lint.reader_check(unquoted)["counts"]
        english = uk_lint.english_text(reply)
        if english is not reply:  # em-dash is an English rule: count it only on English paragraphs
            c = {**c, "em_dash": lint.reader_check(lint.QUOTED.sub(lint.quoted, english))["counts"]["em_dash"]}
        if CHECK_ITEM.search(prose) or NO_ID_ITEM.search(prose) or len(ROW_ITEM.findall(prose)) > 1:  # a CHECK report is a numbered list: its numbered items are not list items to report
            c = {**c, "bullets": max(0, c["bullets"] - len(NUMBERED.findall(prose)))}
        for key, label in (("em_dash", "em-dash"), ("bold_spans", "bold span"), ("headers", "header"), ("bullets", "list item")):
            if c[key]:
                problems.append(f"{c[key]} {label}(s)")
        hits = approved(lint.lint_detail(reply, "descriptive"), lint.strip_code(reply), load_glossary(event))
        slop = sum(1 for h in hits if h["category"] == "slop_word")
        if slop:
            problems.append(f"{slop} slop word(s)")
    if OPENERS.search(reply):
        problems.append("a filler opener")
    if CLOSERS.search(reply):
        problems.append("a filler closer")
    if problems and to_model:
        text = "promova reply check of your previous reply: " + "; ".join(problems) + ". Answer in prose."
        print(json.dumps({"hookSpecificOutput": {"hookEventName": "Stop", "additionalContext": text}}))
    elif problems:
        print(json.dumps({"systemMessage": "promova reply check: " + "; ".join(problems) + ". Answer in prose."}))
    return 0


def main():
    if os.environ.get("EVAL_PROMOVA_HOOKS") == "0":
        return 0
    for stream in (sys.stdout, sys.stderr):  # the harness reads UTF-8, the Windows console default is not
        stream.reconfigure(encoding="utf-8")
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))  # bytes: a Windows text stdin decodes cp1252
    except Exception:  # noqa: BLE001
        return 0
    try:
        name = event.get("hook_event_name", "")
        if name == "PostToolUse":
            return post_tool_use(event)
        if name == "Stop":
            return stop(event, "--to-model" in sys.argv[1:])
    except Exception:  # noqa: BLE001  advisory hook: a crash must never block or loop the session
        return 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
