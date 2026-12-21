import pytest

from trie_autocomplete.trie import Trie, TrieError


class TestInsertAndContains:
    def test_a_fresh_trie_is_empty(self):
        assert len(Trie()) == 0

    def test_insert_then_contains(self):
        t = Trie()
        t.insert("cat")
        assert t.contains("cat")

    def test_a_prefix_is_not_itself_contained(self):
        t = Trie()
        t.insert("cat")
        assert not t.contains("ca")

    def test_len_counts_distinct_words(self):
        t = Trie()
        t.insert("cat")
        t.insert("car")
        assert len(t) == 2

    def test_reinserting_the_same_word_does_not_double_count(self):
        t = Trie()
        t.insert("cat")
        t.insert("cat")
        assert len(t) == 1

    def test_empty_string_is_refused(self):
        with pytest.raises(TrieError, match="empty"):
            Trie().insert("")

    def test_negative_weight_is_refused(self):
        with pytest.raises(TrieError, match="weight"):
            Trie().insert("x", weight=-1)

    def test_default_weight_is_one(self):
        t = Trie()
        t.insert("cat")
        assert t.weight_of("cat") == 1

    def test_repeated_insert_accumulates_weight(self):
        t = Trie()
        t.insert("cat", weight=3)
        t.insert("cat", weight=2)
        assert t.weight_of("cat") == 5

    def test_weight_of_a_missing_word_is_zero(self):
        assert Trie().weight_of("nope") == 0

    def test_weight_of_a_prefix_that_is_not_a_word_is_zero(self):
        t = Trie()
        t.insert("cat")
        assert t.weight_of("ca") == 0


class TestSuggest:
    def test_empty_prefix_returns_everything(self):
        t = Trie()
        t.insert("cat")
        t.insert("dog")
        assert sorted(t.suggest("")) == ["cat", "dog"]

    def test_no_matches_returns_empty_list(self):
        t = Trie()
        t.insert("cat")
        assert t.suggest("xyz") == []

    def test_ranked_by_weight_descending(self):
        t = Trie()
        t.insert("cat", weight=1)
        t.insert("car", weight=10)
        assert t.suggest("ca") == ["car", "cat"]

    def test_ties_break_alphabetically(self):
        t = Trie()
        t.insert("cat", weight=5)
        t.insert("car", weight=5)
        assert t.suggest("ca") == ["car", "cat"]

    def test_a_prefix_that_is_itself_a_word_is_included(self):
        t = Trie()
        t.insert("car")
        t.insert("cart")
        assert sorted(t.suggest("car")) == ["car", "cart"]

    def test_limit_truncates_results(self):
        t = Trie()
        for word, weight in [("a1", 3), ("a2", 2), ("a3", 1)]:
            t.insert(word, weight=weight)
        assert t.suggest("a", limit=2) == ["a1", "a2"]

    def test_limit_none_returns_everything(self):
        t = Trie()
        t.insert("a1")
        t.insert("a2")
        assert len(t.suggest("a", limit=None)) == 2

    def test_a_nonexistent_prefix_node_returns_empty_without_erroring(self):
        t = Trie()
        t.insert("cat")
        assert t.suggest("dog") == []


class TestRemove:
    def test_removing_an_absent_word_returns_false(self):
        assert Trie().remove("nope") is False

    def test_removing_present_word_returns_true(self):
        t = Trie()
        t.insert("cat")
        assert t.remove("cat") is True

    def test_removed_word_is_no_longer_contained(self):
        t = Trie()
        t.insert("cat")
        t.remove("cat")
        assert not t.contains("cat")

    def test_removed_word_no_longer_appears_in_suggestions(self):
        t = Trie()
        t.insert("cat")
        t.insert("car")
        t.remove("cat")
        assert t.suggest("ca") == ["car"]

    def test_len_decreases(self):
        t = Trie()
        t.insert("cat")
        t.insert("car")
        t.remove("cat")
        assert len(t) == 1

    def test_removing_a_word_does_not_affect_a_sibling_sharing_its_prefix(self):
        """A naive removal that deletes the whole chain of nodes for a
        word would also delete nodes 'car' and 'cart' still need."""
        t = Trie()
        t.insert("car")
        t.insert("cart")
        t.remove("cart")
        assert t.contains("car")
        assert not t.contains("cart")

    def test_removing_a_word_does_not_affect_a_prefix_word(self):
        t = Trie()
        t.insert("car")
        t.insert("cart")
        t.remove("car")
        assert not t.contains("car")
        assert t.contains("cart")

    def test_removal_prunes_dead_nodes(self):
        """Not observable from the public API directly, but exercised via
        words(): after removing the only word down a branch, nothing
        along that branch should linger and show up as a spurious
        (non-word) path - checked indirectly by confirming the trie
        behaves as if that branch never existed."""
        t = Trie()
        t.insert("xyz")
        t.remove("xyz")
        assert t.suggest("x") == []
        assert t.suggest("") == []

    def test_removing_twice_the_second_time_returns_false(self):
        t = Trie()
        t.insert("cat")
        t.remove("cat")
        assert t.remove("cat") is False


class TestWords:
    def test_returns_every_word_sorted(self):
        t = Trie()
        for w in ["banana", "apple", "cherry"]:
            t.insert(w)
        assert t.words() == ["apple", "banana", "cherry"]

    def test_empty_trie_has_no_words(self):
        assert Trie().words() == []
