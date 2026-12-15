# Example 3: gate a release before it ships

Synthetic data in `docs/examples/data/ex3/` and rules in `tools/examples/`. Commands run by `tests/test_examples.py`.

**Scenario.** You are about to publish a short post and a release folder. Three independent questions: is the text allowed, did a panel actually agree it is good, and is the folder you uploaded the folder you reviewed?

## Step 1: lint the text

`tools/examples/post_rules.json` holds placeholder limits (set yours from the platform's current documentation) and a banned-phrase list.

```bash
python tools/post_lint.py --rules tools/examples/post_rules.json --platform short --text-file docs/examples/data/ex3/draft-good.txt
```
```
RESULT: PASS receipt=e5b04c2d3a6f
```

The receipt is the first 12 hex characters of sha256(platform + text). Cite it in your log entry; change one character and the receipt changes, so a log line proves which draft was linted.

```bash
python tools/post_lint.py --rules tools/examples/post_rules.json --platform short --text-file docs/examples/data/ex3/draft-bad.txt
```
```
  - 3 hashtag(s), over maximum 2
  - banned phrase: 'game-changer'
  - banned phrase: 'revolutionary'
  - URL in body (rules say links go elsewhere)
  - leftover placeholder: 'TODO'
RESULT: FAIL
```

An unknown platform name or an empty draft fails; a missing rule is never a pass.

## Step 2: score it with a panel

Three reviewers grade against one rubric. `docs/examples/data/ex3/panel.json` has one reviewer who could not read Safety (null) and a wide split on Accuracy.

```bash
python tools/rubric_panel.py docs/examples/data/ex3/panel.json
```
```
Accuracy                 median 4        n=3 DISAGREE
Clarity                  median 4        n=3 OK
Safety                   median 4.5      n=2 OK
overall: 4.12
  - Accuracy: graders differ by 3
RESULT: HOLD
```

The overall score clears the 4.0 bar, and the verdict is still HOLD: a 5 and a 2 on the same criterion means the graders are not reading the same thing, and a median hides that. A null is "not read", never 0; a criterion with fewer readings than `min_graders` makes the whole result HOLD instead of quietly averaging what is left.

## Step 3: freeze and verify the bundle

```bash
python tools/sha_verify.py create release/ --out release/SHA256SUMS
python tools/sha_verify.py check release/SHA256SUMS --strict
```
```
OK       bundle-a.txt
OK       bundle-b.json
RESULT: PASS
```

Edit one byte of a file after review and the check prints `FAILED   bundle-a.txt` and exits 1. `--strict` also fails on files nobody listed. Entries that climb out of the folder (`../x`) or are absolute are `UNSAFE` and never opened.

## What this does and does not give you

- Mechanical checks are cheap and tireless; they catch the boring failures (a placeholder left in, a number that drifted, a changed file).
- A panel of three models is still three correlated opinions. Use different model families, and keep one human or one measurement in the loop for claims that matter.
- Nothing here publishes anything. It decides PASS or HOLD; acting on it is yours.
