# English rules

These rules add to the rules of SKILL.md for English text. SKILL.md gives the rules for all languages, and this file does not repeat them. If a rule here changes the meaning or a tense or aspect distinction of the source, the fidelity rule in SKILL.md comes first.

## The Document

1. Procedural text: imperative mood, 20 words per sentence. Descriptive text: simple tenses, 25 words per sentence, six sentences per paragraph at most.
4. Use simple tenses. No present perfect ("has completed" → "completed"). No "-ing" verb after a comma (", making it easy" → new sentence). Example of active voice with the actor from the source: "You run the migration."
5. Modals: can, will, must. Never should, would, may, might, could. A required "should" becomes "must". An optional one is deleted. A "may" or "might" that states a possibility becomes "can": "may depend" becomes "can depend".
6. Use complete grammar. No contractions, keep articles, keep "that". Write short sentences, not telegraph style.
7. No semicolons. Write two sentences, or name the relation.
8. Use `make sure that` for check, verify, confirm, validate, ensure. Use `configuration` for config, settings, options. Break noun chains over three words with a preposition ("the timeout value for the connection pool").
9. In a new text, a definition has under ten words, one per sentence.
10. Words that carry no fact: simply, seamlessly, robust, powerful, comprehensive, leverage, crucial, "in order to", "it is worth noting". No "not just X, it is Y". No decorative triplets. No "in conclusion".
11. A vertical list: colon on the lead-in, uppercase start, one instruction per item.

Use American spelling. `references/languages/en/word-swaps.md` maps the overused words to plain ones.

Before (AI output):

> **Connection timeouts.** If sqlpipe hangs or fails with `dial tcp: i/o timeout`, check that the host running sqlpipe can reach the Postgres port (usually 5432) — this is often a security group or firewall rule blocking the connection. If you're connecting to a managed database (RDS, Cloud SQL, etc.), confirm the instance allows connections from sqlpipe's IP.

After (procedural, headed, numbered):

> ## Connection timeouts
>
> sqlpipe stops with `dial tcp: i/o timeout` when it cannot connect to the Postgres port (5432 by default).
>
> 1. Make sure that the host that runs sqlpipe can connect to the Postgres port. A firewall or security group usually blocks it.
> 2. If the database is managed (RDS, Cloud SQL), make sure that the instance accepts connections from the IP of sqlpipe.

## The Reply

4. Example of a short definition: "idempotent (safe to run twice)".
5. No contractions. Examples of openers and closers: "Great question", "Let me know".

Before: The failure stems from control-plane leader election during pod churn — nothing to worry about!
After: The pods restarted and the queue lost its leader for a short time. It recovered without help. You do not have to do anything.

## Self-Check Before You Deliver

2. Document: count the words in your three longest sentences. Over 20 or 25, split. Search for `'`, `has been`, `should`, `may`, `;`, `—`, `, making`, `**`, `check`, `verify`, `config`, and any heading that covers fewer than three sentences. Fix each hit. Read each step: does it need a host, a flag, or a prior step that the source does not name? If so, do not add it. Name the gap in the reply.

## Modes

In Strict, say once that no tool guarantees compliance. When the user asked for compliance, end with one sentence: no tool can guarantee ASD-STE100 compliance, and the standard is a free download at asd-ste100.org.

## Use cases beyond documentation

### Error messages and CLI output

Pattern: state what happened (simple past), state the cause if known, give the command or condition that fixes it.

### Incident reports and postmortems

Mode: descriptive, simple past only. A timeline in present perfect ("we have identified") hides when things happened.

STE bans hedges such as "may have impacted". The report states what is known and says "unknown" for the rest.

### Instructions for AI agents (prompts, AGENTS.md, skills)

- No "should". A model reads "should" as optional. Write "must" or delete the rule.
