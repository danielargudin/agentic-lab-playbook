# Contributing

Thanks for helping. This repo values **verifiable** over impressive.

- Open an issue first for anything larger than a typo or a source link.
- Every number or command needs a source link, or must be marked `[VERIFY]`.
- Code is Python standard library only, with a test in `tests/`. Run `python -m unittest discover -s tests` (pytest collects only the tool tests, not the feature tests; see `CLAIMS-AND-EVIDENCE.md` A2).
- No credentials, private paths, employer or customer data, personal information, or proprietary text. Pull requests that include them will be closed. `tests/test_public_tree_denylist.py` checks the common shapes; it cannot check names or prose, so read your own diff.
- Keep prose plain. Explain jargon on first use.
- By contributing you agree your work is released under the MIT licence.

See `GOOD-FIRST-ISSUES.md` for starter tasks and `CODE_OF_CONDUCT.md` for how we behave.
