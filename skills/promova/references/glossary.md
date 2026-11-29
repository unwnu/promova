# Glossary

A glossary holds the terms and the word replacements of a team or a person. When the skill writes or rewrites text, it applies the replacements. The PostToolUse hook only gives advice. It never changes a file.

## Format

A glossary file is Markdown with two sections. Each section is a table.

```markdown
## Терміни

| мова | термін | примітка |
|---|---|---|
| uk | задача | одиниця роботи в Jira |

## Заміни

| мова | уникати | писати | контекст |
|---|---|---|---|
| uk | таска | задача | робоча одиниця в Jira |
| uk | фіч* | функція |  |
| en | utilize | use |  |
```

- `мова` is `uk` or `en`. A row applies only to paragraphs that the language rule marks as that language.
- `уникати` without `*` matches a whole word. With `*` at the end it matches a stem and its word forms. A hyphen or an apostrophe inside a word continues the word.
- `контекст` says where the replacement fits. Apply a row only where its context fits.
- `Терміни` are protected. A replacement never changes a term. A replacement whose `уникати` equals a term of the same language is a configuration error, and the row is ignored.
- Code blocks, inline code, URLs, paths, file names, and text in «», “” and "" are protected.

## File locations

The glossary has two levels:

1. Project level: `.claude/promova-glossary.md` in the current working directory.
2. User level: `$CLAUDE_PLUGIN_DATA/promova-glossary.md`, the persistent storage of this plugin.

Both files are merged. When a row of the project file and a row of the user file have the same key, the project row wins. The key is (`мова`, `уникати`) for a replacement and (`мова`, `термін`) for a term. An empty file counts as absent.

## Loading

Before you write or rewrite text, load the glossary and apply its replacements. If the session context has a `Glossary:` line, run its command: it has absolute paths and also works in Codex. Otherwise run the glossary command that SKILL.md gives. Claude Code fills in the paths of that command in SKILL.md, not in this file.

The command prints the merged glossary, with the level of each row, or `No glossary found.` Configuration errors go to standard error.

## Managing the glossary

When the user asks to manage the glossary, do one of these operations:

- Show the glossary: run the command that «Loading» names, and show the output. Name the level of each row.
- Add or change a project row: edit `.claude/promova-glossary.md` in the current working directory. If the file does not exist, create it with both section headers.
- Add or change a user row: edit the user glossary file that SKILL.md names. If SKILL.md says that the user level is not available, say that the user level needs an installation from the marketplace, and offer the project level instead.
- Clear the project glossary: delete `.claude/promova-glossary.md`.
- Clear the user glossary: delete the user glossary file that SKILL.md names. If the user level is not available, say so.

Edit only these two files. The skill files, the scripts, and this reference stay unchanged.
