# Retro: duplicate comment after a retry (synthetic)

## What happened
A retry posted the same comment twice because the first response never arrived.

## Root cause
The action key used the raw account spelling, so "@Acme" and "acme" produced two different keys and the second attempt looked new.

## Fix
Normalise the account spelling and hash the normalised text before keying.

## Wider fix
Swept every keyed store in the toolkit for raw-string keys; found no other one.

## Check that would have caught it
`features/never_twice/test_never_twice.py` asserts that two spellings of one account collide; run `python -m unittest discover -s tests`.
