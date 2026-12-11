# decisions_ledger

**Problem.** The owner answers a question once; three sessions later another agent asks it again. Asking twice wastes the owner's attention and sometimes yields a different answer. See ADR 0001.

**What it does.** Append answered decisions (`id`, `question`, `answer` verbatim, `date`) to a JSON-lines file. `check(question)` ranks prior decisions by keyword overlap (lowercase, stopwords dropped, plural stripped, overlap coefficient). It is deliberately simple and explainable, not semantic search: a miss means "ask", a hit means "read the recorded answer first and cite its id".

**How we use it.** Before any question to the owner, grep the ledger. The answer is stored in the owner's own words; paraphrase is not authority.

**Adopt.**
```
python decisions_ledger.py decisions.jsonl add "Links in the post body?" "No, first comment only." --date 2026-01-02
python decisions_ledger.py decisions.jsonl check "can the body include a link"
```
Tune `--threshold` (default 0.6). Raise it if you get false matches, lower it if rephrasings slip through.

Test: `python test_decisions_ledger.py`
