# Corrections

This page lists statements this repository made that were wrong, or that a reader could not check. Each row gives what we said, what is true, since when it was wrong and when we corrected it. A wrong statement that is not on this page is a fault of this page, and readers can open an issue.

Faults of the code are on another page: [INCIDENTS.md](INCIDENTS.md).

| Id | What we said | What is true | Wrong since | Corrected | What keeps it corrected |
|---|---|---|---|---|---|
| `pytest-in-contributing` | `CONTRIBUTING.md`: run pytest before a pull request. | pytest collected 26 of the 99 tests of that day. It does not load the tests in `features/`. | 2026-12-11, `88d557a` | 2026-12-14, `2c863c4` | Nothing. See `pytest-in-template`: the same words stayed in another file. |
| `tests-227` | README, `AGENTS.md`, START-HERE and CLAIMS: 227 tests. | 235 ran. | after 2026-12-18, when 227 was right | 2026-12-22, `a66d20e` | `test_repo_consistency.CountsMatchDocs.test_stated_test_totals_are_the_real_ones` counts the tests and compares. |
| `never-twice-11` | START-HERE: `never_twice` runs 11 tests. | 15 ran. Four had been added. | 2026-12-18, `30206db` | 2026-12-22, `a66d20e` | The same test. |
| `changelog-300` | `CHANGELOG.md`: 300 tests. | 301 ran. | 2026-12-23, `cefee24` | 2026-12-25, `42779d7` | The same test, which reads the changelog too since then. |
| `verify-in-30-seconds` | README heading "Verify in 30 seconds", above the command that runs every test. | That command took 2 minutes 14 seconds for 319 tests in a fresh clone (Windows, Python 3.14, 2026-12-27). The heading dates from a day with 99 tests. | not recorded; the heading is from 2026-12-11, `fb3dcba` | 2026-12-27 | `test_corrections` fails if the words come back. The README now starts with a command that takes seconds, and gives the time measured. |
| `runs-in-1-minute` | START-HERE: "Check that it runs (1 minute)", above the same command. | As above: over two minutes. | not recorded; the words are from 2026-12-14, `a806565` | 2026-12-27 | `test_corrections` |
| `every-rule-an-incident` | README, first paragraph: "Every rule is tied to a dated incident." | 10 of the 34 rules in `AGENT_STANDARDS.md` name a decision record. The other 24 name none. The incident records are private, so a reader cannot check any of them. | 2026-12-11, `fb3dcba` | 2026-12-27 | `test_corrections` |
| `pytest-in-template` | The pull request template: "Tests pass: `python -m pytest -q tests`". | That command does not run the tests in `features/`. `CONTRIBUTING.md` was corrected on 2026-12-14 and the template was missed. | 2026-12-11, `88d557a` | 2026-12-27 | `test_corrections` |
| `pytest-in-guides-faq` | `guides/FAQ.md`: "How do I run the tests? `python -m pytest -q tests`". | As above: that command does not run the tests in `features/`. It is the third page with the same words, and the correction of the template on the same day missed it. | 2026-12-11, `88d557a` | 2026-12-27 | `test_corrections` |
| `each-rule-points-at-an-adr` | `AGENTS.md`: the rules are numbered, "each pointing at the ADR that explains it". | 10 of the 34 rules name a decision record (ADR). The other 24 name none. | 2026-12-11, `fb3dcba` | 2026-12-27 | `test_corrections` |
| `self-grade` | `SCORECARD.md`: we gave ourselves 4.74 out of 5, with 5 for honesty. | It was our own grade on our own list of criteria. No person other than the owner has reviewed this repository. A reader cannot check a grade. | could not be checked from 2026-12-14, `2c863c4` | 2026-12-27: the file is removed. Its list of what is still open is in [LIMITS.md](LIMITS.md). | `test_corrections` fails if the file comes back. |
| `picture-with-numbers` | The picture at the top of the README, as it stood on 2026-12-27: "12 skills", "10 ADRs", "9 tested features". | The numbers were right that day, but no script can keep numbers in a picture right, and we had not recorded how the picture was made or under which licence. | could not be checked from 2026-12-11, `88d557a` | 2026-12-27: the picture is removed. The numbers are in the facts line, which a script counts. | `test_corrections`, and `test_facts` for the line. |

## Check it yourself

```
python tests/test_corrections.py
```

In a full clone it looks up every commit named above. Everywhere it checks that each row is complete, that the old words of the rows from 2026-12-27 are in no page but this one and the changelog, and that the two removed files are gone. It cannot check that this list is complete.
