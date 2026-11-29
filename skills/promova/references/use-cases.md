# Use cases beyond documentation

STE was built for aircraft maintenance manuals. The same properties transfer to any text where a misreading has a cost: one meaning per word, short sentences, condition-first commands. Each case below names the mode and the adaptations. The `rules.md` file of the language package gives the sentence limits, the word choice, and the grammar.

## Error messages and CLI output

Mode: procedural. An error message is an instruction to a reader who is in the middle of a failure.

Pattern: state what happened, state the cause if known, give the command or condition that fixes it.

In this example, the source gives the database, the user `app`, the cause, and `DB_PASSWORD`.

> Before: Oops! Something went wrong while attempting to establish a connection. Please ensure your credentials are properly configured and try again.
> After: Connection to the database failed. The password for user `app` was not correct. Set `DB_PASSWORD` and connect again.

## Runbooks and standard operating procedures

Mode: procedural. An on-call runbook is a maintenance manual, which is the text type that STE was written for.

- Every step is imperative, one instruction per step, condition first.
- A warning comes before its step: command first, risk second.
- No sentence is longer than the limit of the language package for procedural text.

## Incident reports and postmortems

Mode: descriptive.

In this example, the source gives the times, the share of failed requests, and the cause.

> Before: We have identified an issue that may have impacted some users' ability to access the service.
> After: Between 14:02 and 14:31 UTC, 12% of requests failed. A deploy at 14:00 removed the cache warmup step.

Keep the uncertainty that the source states. The report separates what is known from what is not known.

## Commit messages and PR descriptions

Mode: imperative subject line, descriptive body. The convention already matches STE. Apply the word choice and the sentence limit of the language package to the body. Delete "this PR aims to". Write the draft of an MR description in a `.md` file, so that the file hook reports its violations.

## API changelogs and release notes

Mode: descriptive. One entry, one change, one sentence where possible. A "Breaking:" entry follows the warning pattern, command first: "Update your calls to `v2/users`. The `name` field split into `first_name` and `last_name`."

## Instructions for AI agents (prompts, AGENTS.md, skills)

Mode: procedural. A system prompt is a procedure for a reader that cannot ask questions.

- One instruction per sentence keeps each rule quotable and hard to half-follow.
- One word, one meaning stops the model from treating "check", "verify", and "validate" as three operations.
- A condition first ("If the build fails, stop") beats a trailing condition, which models drop.

## Support macros and status-page updates

Mode: descriptive, with the sentence limit of the language package. Many readers of these messages are non-native speakers.

In this example, the source gives the length of the outage and the state of the uploads.

> Before: We sincerely apologize for any inconvenience this may have caused.
> After: The API was down for 18 minutes. Uploads made during this time were saved and will process today.

## Translation and localization prep

Mode: strict. STE was written so that non-native maintenance crews can read English manuals. The same rules prepare text for machine translation. One meaning per word and complete grammar remove many ambiguities that a translator must otherwise guess at.

## UI copy and empty states

Mode: procedural, hard length limits. Buttons and labels are technical names and are exempt. Body copy follows the rules: "No projects yet. Create a project to start."

## Chat messages and announcements

Mode: descriptive. Use the names from the menu, not the keys of the configuration. Write short sentences. Give one fact in each sentence.

## Where STE does not fit

Do not use STE for marketing pages, launch posts, blog posts, or brand writing. STE removes persuasion. Write those texts in your own voice, and use STE for the docs that they link to.
