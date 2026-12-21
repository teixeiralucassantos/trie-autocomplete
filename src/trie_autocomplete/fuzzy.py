"""Typo-tolerant lookup: every word in a Trie within a given Levenshtein
edit distance of a query.

**Walking the trie with a shared dynamic-programming row, not comparing
the query against every word independently.** Computing edit distance
word-by-word is correct but throws away the trie's whole reason for
existing: two words sharing a prefix share almost all of the DP work too.
Carrying one DP row down each trie edge, and pruning a branch as soon as
every entry in its row exceeds the max distance, turns this into roughly
"the parts of the trie actually within reach" rather than "every word,
compared from scratch".
"""

from __future__ import annotations

from .trie import Trie, _Node

__all__ = ["fuzzy_search"]


def fuzzy_search(
    trie: Trie, query: str, *, max_distance: int
) -> list[tuple[str, int]]:
    """Every word in ``trie`` whose Levenshtein distance from ``query`` is
    at most ``max_distance``, as ``(word, distance)`` pairs sorted by
    distance then alphabetically.

    Standard (unweighted) Levenshtein: insertion, deletion and
    substitution each cost 1; no transposition shortcut, so "teh" is
    distance 2 from "the" (substitute e->h, h->e), not 1 - a deliberate
    simplification documented rather than silently assumed.
    """
    if max_distance < 0:
        raise ValueError(f"max_distance must be non-negative, got {max_distance}")
    first_row = list(range(len(query) + 1))
    results: list[tuple[str, int]] = []
    for char, child in trie._root.children.items():
        _search_node(child, char, char, query, first_row, max_distance, results)
    results.sort(key=lambda item: (item[1], item[0]))
    return results


def _search_node(
    node: _Node,
    letter: str,
    word_so_far: str,
    query: str,
    previous_row: list[int],
    max_distance: int,
    results: list[tuple[str, int]],
) -> None:
    columns = len(query) + 1
    current_row = [previous_row[0] + 1]
    for column in range(1, columns):
        insert_cost = current_row[column - 1] + 1
        delete_cost = previous_row[column] + 1
        substitute_cost = previous_row[column - 1] + (
            0 if query[column - 1] == letter else 1
        )
        current_row.append(min(insert_cost, delete_cost, substitute_cost))

    if node.is_word and current_row[-1] <= max_distance:
        results.append((word_so_far, current_row[-1]))

    # Prune: if every entry in this row already exceeds max_distance, no
    # word extending word_so_far can ever come back down to an acceptable
    # distance (each further character can only add to the achievable
    # minimum, never reduce it below this row's own minimum), so there is
    # nothing more to find below this node.
    if min(current_row) > max_distance:
        return
    for char, child in node.children.items():
        _search_node(
            child, char, word_so_far + char, query, current_row,
            max_distance, results,
        )
