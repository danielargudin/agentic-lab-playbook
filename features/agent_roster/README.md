# agent_roster

**Problem.** You wrote specialist agents, and the lead agent still launches the generic one. One role file has a typing slip in its settings, so Claude Code leaves it out without a word. The same role file exists in two or three folders, and the copies drift apart. Our own numbers, and what did not work, are in the [case study](../../docs/CASE-STUDY-AGENT-ROUTING.md).

**What it does.**

- `launch_hook.py` runs before every agent launch in Claude Code. For a generic launch it names the one to three best roles from the short description. It is advice: it never blocks and gives no permission decision.
- `agent_roster.py` keeps one source for all role files: a check of the files, install with a backup, a drift check, a rollback, a count of what was launched, and a measurement of how often the suggestion is right.
- `example/` is a made-up roster of five roles, so you can try everything before you write your own.

Needs Python 3.10 or newer, nothing else. Suggest, install, check and measure work without Claude Code; only the hook needs it.

## Try it (writes only to `demo`)

```
cd features/agent_roster
python agent_roster.py suggest "Fix the login test"
python agent_roster.py install --target demo/agents
python agent_roster.py install --target demo/agents --apply
python agent_roster.py check --target demo/agents
python agent_roster.py evaluate example/labelled.tsv --errors
```

The first command prints `systems-engineer 4 Code, automation and repository changes with tests`. The `--apply` line prints the exact command that undoes it.

## Use it for your own roles

1. Copy `example/` to a folder of your own and pass it as `--source`, before the command: `python agent_roster.py --source ../my-roster lint`. Put your role files in `roles/`, text that several roles share in `blocks/` (a line `@include NAME` pulls it in), and one row per role in `roster.tsv`: `role`, `use_when`, `triggers`, `reviewer`. Extra columns are allowed. Put the busiest roles first, because a tie goes to the earlier row.
2. Install: `python agent_roster.py --source ../my-roster install --target ~/.claude/agents`, read the plan, then add `--apply`. Run it once per folder: a project's own `.claude/agents` wins over the one in your home folder, so check both.
3. Hook: `python agent_roster.py --source ../my-roster settings --log ~/.claude/agent-launches.jsonl` prints the entry. Merge it into `~/.claude/settings.json` yourself; this tool never edits your settings. The hook runs from this folder, so keep the folder where it is. It suggests only roles that are installed.
4. After a week: `python agent_roster.py --source ../my-roster scorecard ~/.claude/agent-launches.jsonl`.

(`~` works in PowerShell and in POSIX shells, not in `cmd`.)

Triggers are plain words separated by `|`: `word`, `word*` (starts with), `^word` (only as the first word, 3 points), `~word` (vague, half a point). Any other hit is worth its number of words.

## What install does and refuses

- Without `--apply` it only prints the plan.
- It refuses everything when one installed file was changed outside the source, and prints that file's hash. Carry the change into the source, or accept the loss with `--accept HASH`; the old text stays in the backup.
- Files it did not install are listed and left alone.
- If a write fails, the files already written are put back. If the process is killed, the next run stops and prints the right rollback command.
- Records and backups are in `agent-roster-state` beside the target folder. A rollback moves added roles there; role files are never deleted.
- A role that you removed from the source stays installed and counts as drift until you delete it by hand.

## Measure before you trust it

Make a table with the columns `description` and `role` from your real launches. `--part train` and `--part hold` split it by hash, about two thirds to one third, and a repeated description never lands on both sides. Write triggers while looking at `--part train --errors` only, then run `--part hold` once. `--part hold --errors` is refused, because words written after reading those misses are no longer tested by them. Always read the two "always naming" lines: a suggestion that does not beat them is not worth showing.

## Limits

- Plain word matching. It does not understand the job, and a job in other words gets the wrong role or none.
- The log holds the time, eight characters of the session id, known role names and the suggestions, never the description or the prompt. It knows about launches only: not whether a job finished, was reviewed or was any good.
- The settings entry uses the `args` form of a Claude Code hook. An older version that does not know `args` was not tried.
- The hook has a limit of 5 seconds in the settings entry. It took about 80 ms per launch (median of 40, 2026-12-27, one busy Windows PC). On Windows it skips project folders on a network drive; on Linux and macOS it cannot tell.
- `lint` knows the settings faults we have met, such as a colon without quotes. It is not a YAML reader.
- Two copies of the source would bring the drift back. Keep one.

Tests: `python test_agent_roster.py`. With Claude Code installed, `python claude_code_check.py` starts the real program against a stand-in model on your own machine (no account, no cost) and checks that the advice arrives and that a missing hook does not stop the launch.
