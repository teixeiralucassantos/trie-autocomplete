# trie-autocomplete

Prefix autocomplete over a trie: weighted, ranked suggestions,
typo-tolerant fuzzy lookup, and removal that actually prunes dead
branches instead of leaking nodes forever.

## Problem

Two things that look like simple extras are where most from-scratch tries
go wrong:

- **Removing a word.** The easy version unsets a flag on the final node
  and calls it done, which is correct but leaves every node on that
  word's unique path sitting in memory forever - a trie that has had many
  words inserted and removed over its lifetime accumulates dead
  single-child chains that no lookup can ever reach a real word through,
  but that every lookup still has to walk past.
- **Fuzzy (typo-tolerant) lookup.** Computing Levenshtein distance between
  the query and every word independently is correct but throws away the
  one thing a trie is for: words sharing a prefix share almost all of
  that computation too.

## Decisions worth knowing

- **Removal prunes back up the path it descended**, deleting any node
  left with no children and no longer marking the end of any other word,
  stopping as soon as it hits one that is still needed - `car` staying
  intact after removing `cart`, and vice versa, is the behavior this
  guards.
- **Fuzzy search carries one Levenshtein DP row down each trie edge**,
  rather than diffing the query against every stored word from scratch.
  A branch is abandoned as soon as every entry in its row already exceeds
  `max_distance`, because each further character can only add to the
  achievable minimum distance, never reduce it - correctness is unchanged
  by the pruning (verified directly against an independent, unpruned
  reference implementation), only speed.
- **No transposition shortcut.** This is plain Levenshtein distance
  (insertion/deletion/substitution, each cost 1); `"teh"` is distance 2
  from `"the"`, not 1, because there is no special-cased discount for an
  adjacent swap (that would be Damerau-Levenshtein, a different, pricier
  metric). Documented rather than silently assumed either way.
- **Suggestions rank by weight, descending, then alphabetically** - never
  by insertion order, which would make results change for reasons a user
  looking at the UI has no way to see.

## Usage

```python
from trie_autocomplete import Trie, fuzzy_search

t = Trie()
t.insert("python", weight=500)
t.insert("pytorch", weight=300)
t.suggest("py")                        # ["python", "pytorch"]

fuzzy_search(t, "pyhton", max_distance=2)   # [("python", 2)]
t.remove("pytorch")
```

## Tests

`pytest` (42 tests), the fuzzy search fuzzed against 150 random
word/query pairs checked against an independent reference Levenshtein
implementation, plus an end-to-end demo with a realistic weighted
search-autocomplete scenario and a 3,000-word timing check.

- The fuzzy-search pruning was the real risk here - a search that prunes
  too aggressively silently returns *fewer* results than it should,
  which nothing but a comparison against ground truth would catch.
  `TestAgainstReferenceImplementation` does exactly that, and it passed
  clean on the first implementation; the design (prune only when every
  entry in the row already exceeds the budget) is what made that so.
- `test_removing_a_word_does_not_affect_a_sibling_sharing_its_prefix` and
  its counterpart (removing a word that is itself a prefix of another
  word) are the two directions a pruning bug would show up in; both
  passed, confirming the "stop pruning as soon as a node is still
  needed" check is doing its job.

## Known limitations

- Fuzzy search is plain Levenshtein distance; no Damerau-Levenshtein
  (adjacent-transposition) discount, no keyboard-layout-aware weighting.
- `suggest()` collects every matching word before sorting and truncating
  - `limit` bounds the *returned* list, not the work done to build it;
  there is no early-exit top-k algorithm here.
- Case-sensitive throughout; no normalization (accents, Unicode case
  folding) is applied to inserted or queried strings.
