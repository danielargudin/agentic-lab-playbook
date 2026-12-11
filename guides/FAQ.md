# FAQ

**Is this a product or a library?** Neither. It is a playbook: rules, decision records,
reusable skills and small tested Python tools from running agents day to day.

**Do I need an API key or a GPU?** No. Everything runs on the Python standard library.
The local-model recipes run on an ordinary laptop with a small model.

**Is my data sent anywhere?** Not by this repo. The tools are offline scripts. Local models
run on your hardware once downloaded.

**Can I use it at work?** It is MIT licensed. Models you download have their own licences:
check them (see `ENTERPRISE-OPEN-WEIGHTS.md`). Nothing here contains employer data.

**Which skills format is this?** Claude Code `SKILL.md` files; the ideas port to any agent
that reads instruction files. Copy a folder from `skills/` into `.claude/skills/`.

**A claim looks wrong.** Open an issue with the source. Every number is labelled by source
type or marked `[VERIFY]`; corrections are welcome.

**Why "Qwen4-35B-A3B"?** See `WHAT-THE-NAMES-MEAN.md`.

**How do I run the tests?** `python -m pytest -q tests` (or `python -m unittest discover -s tests`).
