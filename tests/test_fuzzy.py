import random

import pytest

from trie_autocomplete.fuzzy import fuzzy_search
from trie_autocomplete.trie import Trie


def _levenshtein(a: str, b: str) -> int:
    """A plain reference implementation, independent of the trie-walking
    one under test, to check against."""
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        current = [i]
        for j, cb in enumerate(b, start=1):
            current.append(
                min(
                    current[j - 1] + 1,
                    previous[j] + 1,
                    previous[j - 1] + (0 if ca == cb else 1),
                )
            )
        previous = current
    return previous[-1]


def _make_trie(words):
    t = Trie()
    for word in words:
        t.insert(word)
    return t


class TestExactAndClose:
    def test_exact_match_is_distance_zero(self):
        t = _make_trie(["cat"])
        assert fuzzy_search(t, "cat", max_distance=0) == [("cat", 0)]

    def test_one_substitution_within_budget(self):
        t = _make_trie(["cat"])
        assert fuzzy_search(t, "cot", max_distance=1) == [("cat", 1)]

    def test_one_substitution_over_budget_is_excluded(self):
        t = _make_trie(["cat"])
        assert fuzzy_search(t, "cot", max_distance=0) == []

    def test_one_insertion(self):
        t = _make_trie(["cat"])
        assert fuzzy_search(t, "cart", max_distance=1) == [("cat", 1)]

    def test_one_deletion(self):
        t = _make_trie(["cart"])
        assert fuzzy_search(t, "cat", max_distance=1) == [("cart", 1)]

    def test_no_transposition_shortcut(self):
        """A documented simplification: 'teh' vs 'the' is distance 2
        (substitute both middle/last characters), not 1 - there is no
        special-cased adjacent-swap discount."""
        t = _make_trie(["the"])
        assert fuzzy_search(t, "teh", max_distance=1) == []
        assert fuzzy_search(t, "teh", max_distance=2) == [("the", 2)]


class TestMultipleMatches:
    def test_several_words_within_budget_all_returned(self):
        t = _make_trie(["cat", "cot", "car", "dog"])
        results = dict(fuzzy_search(t, "cat", max_distance=1))
        assert results == {"cat": 0, "cot": 1, "car": 1}

    def test_sorted_by_distance_then_alphabetically(self):
        t = _make_trie(["cat", "bat", "cot"])
        results = fuzzy_search(t, "cat", max_distance=1)
        assert results == [("cat", 0), ("bat", 1), ("cot", 1)]

    def test_empty_trie_returns_nothing(self):
        assert fuzzy_search(Trie(), "anything", max_distance=5) == []

    def test_nothing_within_distance_returns_empty(self):
        t = _make_trie(["zzz"])
        assert fuzzy_search(t, "abc", max_distance=1) == []


class TestValidation:
    def test_negative_max_distance_is_refused(self):
        with pytest.raises(ValueError, match="non-negative"):
            fuzzy_search(_make_trie(["a"]), "a", max_distance=-1)


class TestAgainstReferenceImplementation:
    """The pruning in fuzzy_search exists purely for speed - it must never
    change which words come back, only how fast. Checked directly against
    an independent, unpruned Levenshtein implementation."""

    def test_random_words_and_queries(self):
        rng = random.Random(3)
        alphabet = "abc"
        words = {
            "".join(rng.choice(alphabet) for _ in range(rng.randint(1, 6)))
            for _ in range(150)
        }
        trie = _make_trie(words)
        for _ in range(150):
            query = "".join(
                rng.choice(alphabet) for _ in range(rng.randint(1, 6))
            )
            max_distance = rng.choice([0, 1, 2, 3])
            got = set(fuzzy_search(trie, query, max_distance=max_distance))
            expected = {
                (word, _levenshtein(query, word))
                for word in words
                if _levenshtein(query, word) <= max_distance
            }
            assert got == expected
