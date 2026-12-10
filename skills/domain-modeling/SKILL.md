---
name: domain-modeling
description: Build or extend GLOSSARY.md together with the agent by extracting terms from real files, defining each in plain words, and linking to the enforcing artifact. Use when new terms keep causing misunderstandings or when onboarding an agent.
---

# domain-modeling

A glossary agents and humans can both read. Terms come from the work, not from a template.

## Steps

1. Collect candidates: scan ledgers, lessons, briefs and recent retros for words used as if everyone knew them ("lane", "slice", "gate", "intent"). Count where each appears.
2. For each candidate, find one concrete source line that shows it in use. No source, no entry.
3. Draft the entry in one to three sentences: what it is, what it is not, who acts on it. No synonyms stacked.
4. Add the enforcing artifact if one exists (a script, a lock file, a ledger) so the term is more than a word. If none, say so; that is a gap worth a task.
5. Mark conflicts: two meanings for one word, or two words for one thing. Pick one and note the other as an alias.
6. Ask the owner only about ambiguities the files cannot resolve. Check the ledger first.
7. Keep alphabetical order, bold the term, and cross-reference by name.
8. Run a read test: ask a fresh agent to explain three terms from the glossary alone; fix what it gets wrong.
9. Link the glossary from the main agent instruction file.

## Output

`GLOSSARY.md` entries plus a gap list (terms with no enforcing artifact; conflicting uses).

## Example (ours)

"Lane" appeared for a work channel, a browser lock entry and a GPU. The glossary split it: Lane (a named workstream with one operator) and Lane lock (the file that says which session holds the shared browser). Aliases were listed instead of left implicit.
