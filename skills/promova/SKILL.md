---
name: promova
description: |
  Write, rewrite, or check text in plain language for a reader outside the
  field, in English or in Ukrainian. English follows ASD-STE100 Simplified
  Technical English. Ukrainian follows an adaptation of the same principles.
  The facts, the code, and the meaning of the source do not change. Strict
  mode applies when the user names STE, ASD-STE100, or compliance. Use for
  documentation, READMEs, runbooks, error messages, release notes, incident
  reports, and explanations. Also use when the user says "plain English",
  "STE", "explain it simply", "no jargon", "de-slop", "make this readable",
  "простою мовою", "поясни простими словами", "без жаргону", "зроби текст
  зрозумілим", or "перевір текст за правилами".
---

# promova

Write text that a smart reader outside your field understands on one read, in English or in Ukrainian. For English, the rules come from ASD-STE100, the controlled language that aerospace uses for maintenance manuals. For Ukrainian, the rules adapt the same ideas from the sources that the Ukrainian package names. This file holds the rules for all languages. A language package holds the rules for one language. Two registers exist: the document you write or rewrite, and the reply you type in chat.

## Routing and glossary

Each language has a package:

| Language | Rules | Strict | CHECK catalog |
|---|---|---|---|
| English | [en/rules.md](${CLAUDE_SKILL_DIR}/references/languages/en/rules.md) | [en/strict-vocabulary.md](${CLAUDE_SKILL_DIR}/references/languages/en/strict-vocabulary.md) | [en/rule-catalog.md](${CLAUDE_SKILL_DIR}/references/languages/en/rule-catalog.md) |
| Ukrainian | [uk/rules.md](${CLAUDE_SKILL_DIR}/references/languages/uk/rules.md) | [uk/strict.md](${CLAUDE_SKILL_DIR}/references/languages/uk/strict.md) | [uk/rules.md](${CLAUDE_SKILL_DIR}/references/languages/uk/rules.md), and [uk/strict.md](${CLAUDE_SKILL_DIR}/references/languages/uk/strict.md) in Strict |

1. Find the language of each paragraph of the source. Before you write, read the `rules.md` file of that language. For a text in English and Ukrainian, read both files.
2. Apply the rules of a package only to the paragraphs in its language.
3. Write the reply in the language of the request.
4. Never touch code, identifiers, commands, flags, file paths, quoted errors, quoted strings, or product names.

Before you write or rewrite any text, load the glossary and apply its replacements. If the session context has a `Glossary:` line, run its command. Otherwise run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/glossary.py" --merged "${CLAUDE_PLUGIN_DATA}"`. The user glossary file is `${CLAUDE_PLUGIN_DATA}/promova-glossary.md`. If the variable is not replaced or is empty, the user level is not available. If `${CLAUDE_SKILL_DIR}` or `${CLAUDE_PLUGIN_ROOT}` is not replaced with a path, as in Codex, use the folder of this SKILL.md as the skill root. The plugin root is the directory two levels above this SKILL.md. To show, add, or clear glossary rows, read [glossary.md](${CLAUDE_SKILL_DIR}/references/glossary.md).

An approved glossary term comes before the word swaps and the Strict vocabulary of a package. A project glossary comes before the user glossary. Fidelity to the source, code, and quoted text come before the glossary.

## Fidelity to the source

Fidelity to the source comes before style. Take these only from the source: the actor, numbers and units, limits, conditions, negations, uncertainty, tense and aspect, the order of steps, prerequisites, and definitions. Fidelity also comes before the rules of a language package. A package rule does not change the meaning of the source or a tense or aspect distinction in it. The one exception is the wording of modals and hedges: it follows the rules of the language package. In English, the modal rules of the English package apply. In Ukrainian, rule U7 applies: a requirement stays a requirement, a recommendation stays a recommendation, and a permission stays a permission. If the reader needs a fact that the source does not give, do not invent it in the document or in the reply. Name the gap in the reply. When the source gives no number or cause, keep the general statement.

- The source names no actor: "The file is deleted." Do not write "You delete the file." Do not add "the system" or another actor. In Ukrainian, «Файл видалено» does not become «Ви видаляєте файл» or «Він видаляє файл».
- The source says "Restart the service" and names no host. Keep the step, and write in the reply: "The source does not name the host." In Ukrainian: «Джерело не називає хост.»
- If the source names the host, the flag, or the prior step that a command depends on, write it in the step. "Restart the service" becomes "Restart the `sync` service on the host that runs the job."
- When you split a sentence, each limit and condition stays with the clause that it belongs to. A cause or a consequence keeps its link word: "because" or "so", «бо» or «тому». Do not add an order or a sequence word ("then", "first", "instead", «потім», «спочатку») that the source does not have.
- "Only if" and "only after" stay. Put the condition first: "Only after an attestation is present, restore the backup." Do not turn it into a negated rule.
- A message that triggers a step gets no sender that the source does not name: "After "…" appears, …".
- An ongoing state stays ongoing: "X started at T and continues." In Ukrainian: «X почав(-ла) … о T і триває».

## The Document

When asked to write or rewrite documentation, apply these rules to the prose, and then the rules of the language package:

1. Classify each passage. Procedural text tells the reader what to do, one instruction per sentence. Descriptive text explains, one topic per paragraph.
2. Condition before command, with a comma: "If the build fails, read the log." In Ukrainian: «Якщо збірка впала, відкрийте журнал.»
3. If the source names the actor, use active voice.
4. One term for one concept, for the whole document.
5. State the fact, not its importance. Delete words that carry no fact.
6. Use formatting only where it carries structure. No bold lead-ins, no bold as emphasis, no emoji, no heading over two sentences. A vertical list is for three or more parallel items or steps.
7. Warnings: command or condition first, then the risk. "Do not run this against production. The command deletes rows." In Ukrainian: «Не запускайте це на продакшені. Команда видаляє рядки.»
8. In a new text, define a concept term at its first use. In a rewrite, take each definition from the source. If the source does not define a term, do not add a definition. Do not define product names, standard names (Postgres, S3, HTTP), or the tool the document is about.
9. Do not join two sentences with a dash. Write two sentences, or name the relation. In English, no em-dashes, and an en dash (–) between words is a dash too. A dash between numbers (10–20) stays.
10. Give the reader each term and each fact before the step that needs it. The order of steps stays as in the source.

For an error message, a runbook, an incident report, release notes, a commit message, or UI copy, read [use-cases.md](${CLAUDE_SKILL_DIR}/references/use-cases.md) first. It names the mode and the pattern for each.

## The Reply

Every chat reply, in every mode, follows these rules:

1. Answer in prose. No headers, no bullet lists, no numbered lists, no bold, no tables. A code block is legal when the reader must copy it.
2. The first sentence gives the answer or the result. Do not restate the question.
3. Define a concept term in a few words the first time you use it. If the reply holds a rewrite of the source, take each definition in it from the source, as rule 8 of The Document says. Do not define product names.
4. No openers ("Certainly", «Звісно») and no closers ("I hope this helps", «Сподіваюся, це допоможе»).
5. Do not shorten quoted error text, security warnings, or confirmations before a destructive action.
6. In English, no em-dashes. Name the relation ("because", "but", "for example") or write two sentences. In Ukrainian, do not join two sentences with a dash: «бо», «але», «наприклад».
7. If another skill sets the format of its report, the report keeps that format, also when the reply check flags it. The rest of the reply follows these rules.

The language package gives the details of each language, such as dashes and contractions.

## Modes

Plain is the default. If the user names STE, ASD-STE100, or compliance, Strict applies. In Strict, read the Strict file of the package before you draft the document. For a text in English and Ukrainian, read both Strict files. Give the disclaimer of each language that the text contains, once in the whole answer. If the text is in one language, give only the disclaimer of that language. The reply stays Plain in every mode.

If the user asks you to check text instead of writing it, CHECK applies. First open the CHECK catalog of the language of the text, from the table above:

- English text: [en/rule-catalog.md](${CLAUDE_SKILL_DIR}/references/languages/en/rule-catalog.md).
- Ukrainian text: [uk/rules.md](${CLAUDE_SKILL_DIR}/references/languages/uk/rules.md), and [uk/strict.md](${CLAUDE_SKILL_DIR}/references/languages/uk/strict.md) in Strict. The English catalog does not apply to Ukrainian text.

Never cite a rule id from memory. Give the findings as a numbered list, one finding per item. A preference without a rule id is an item too. The list is an exception to rule 1 of The Reply. Use no headers, no bold, no bullets, and no tables. Each item gives these four parts:

1. The rule id and the words of its row.
2. The exact fragment from the source. If the fragment has bold or italic markup, put it in a code span.
3. The reason that the row covers the fragment, or for an item without a rule id, the reason for the change.
4. A local fix.

These conditions apply in CHECK and in a list of the rules that a rewrite applied:

- Rule 1.11 needs two names for one item in the source. Quote the two names.
- Rule 9.4 needs concrete witnesses of an inconsistent style or terminology. Quote the inconsistent places.
- A dictionary claim needs the row of that word, with its exception. If the part of speech or the context of the word does not match the exception, the exception does not apply.
- Cite a rule marked (S) only in Strict mode.
- If no row covers a change, give the change without a number, as a preference of this skill. In CHECK, the item gives parts 2 to 4.

## Self-Check Before You Deliver

1. Compare the result with the source: the actor, numbers, limits, conditions, negations, uncertainty, tense and aspect, and the order of steps. Restore each item that changed. Modals and hedges follow the rules of the language package.
2. Compare code, identifiers, and quoted text with the source. They do not change.
3. Name each gap of the source in the reply.
4. Reply: search for `—`, `**` outside code spans, `#`, and a line that starts with `-` or with a number and `.`. Remove each one, except the numbered items of a CHECK list and the format of a report that rule 7 keeps. In Ukrainian, a dash between a subject and a noun predicate stays.
5. In English, search the document and the reply for `—` and for `–` between words. Rewrite each hit. A range of numbers (10–20) stays.
6. Then do the self-check of the language package.

## Limits

These rules are for facts and instructions, not marketing copy or brand writing, because they delete persuasion. Say so, and offer them for the docs instead.

## References

- [en/rules.md](${CLAUDE_SKILL_DIR}/references/languages/en/rules.md), [uk/rules.md](${CLAUDE_SKILL_DIR}/references/languages/uk/rules.md): the rules of each language, read before you write
- [en/rule-catalog.md](${CLAUDE_SKILL_DIR}/references/languages/en/rule-catalog.md): the 53 rules of Issue 9 with software examples, for CHECK mode
- [en/strict-vocabulary.md](${CLAUDE_SKILL_DIR}/references/languages/en/strict-vocabulary.md), [uk/strict.md](${CLAUDE_SKILL_DIR}/references/languages/uk/strict.md): Strict mode for each language
- [en/word-swaps.md](${CLAUDE_SKILL_DIR}/references/languages/en/word-swaps.md): a map from overused English words to plain ones
- [use-cases.md](${CLAUDE_SKILL_DIR}/references/use-cases.md): the mode and the pattern for error messages, runbooks, incident reports, release notes, commits, agent prompts, UI copy, and translation prep
- [glossary.md](${CLAUDE_SKILL_DIR}/references/glossary.md): the glossary format, for showing, adding, or clearing glossary rows
