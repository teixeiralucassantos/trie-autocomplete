"""A trie (prefix tree) with weighted entries, ranked prefix lookup, and
removal that actually prunes dead branches instead of leaking memory.
"""

from __future__ import annotations

from dataclasses import dataclass, field

__all__ = ["Trie", "TrieError"]


class TrieError(ValueError):
    pass


class _Node:
    __slots__ = ("children", "weight", "is_word")

    def __init__(self) -> None:
        self.children: dict[str, "_Node"] = {}
        self.weight: int = 0
        self.is_word: bool = False


class Trie:
    """Insert words with a weight (think: search frequency), then look up
    everything that starts with a given prefix, ranked by weight.

    >>> t = Trie()
    >>> t.insert("cat", weight=5)
    >>> t.insert("car", weight=3)
    >>> t.insert("car", weight=2)   # accumulates: car's weight is now 5
    >>> t.suggest("ca")
    ['cat', 'car']
    """

    def __init__(self) -> None:
        self._root = _Node()
        self._size = 0

    def __len__(self) -> int:
        return self._size

    def insert(self, word: str, *, weight: int = 1) -> None:
        if not word:
            raise TrieError("cannot insert an empty string")
        if weight < 0:
            raise TrieError(f"weight must be non-negative, got {weight}")
        node = self._root
        for char in word:
            node = node.children.setdefault(char, _Node())
        if not node.is_word:
            self._size += 1
        node.is_word = True
        node.weight += weight

    def contains(self, word: str) -> bool:
        node = self._find(word)
        return node is not None and node.is_word

    def weight_of(self, word: str) -> int:
        """The accumulated weight of ``word``, or 0 if it is not present
        (never raises, so a caller can use it directly as a sort key)."""
        node = self._find(word)
        if node is None or not node.is_word:
            return 0
        return node.weight

    def remove(self, word: str) -> bool:
        """Remove ``word`` if present, pruning any node left with no
        children and no longer marking the end of any other word, all the
        way back up to (but not including) the root.

        Returns whether anything was actually removed. Pruning matters:
        without it, a trie that has had many words inserted and removed
        over its lifetime accumulates dead single-child chains forever,
        and every lookup pays to walk through nodes that can never again
        be part of a real word.
        """
        path: list[tuple[_Node, str]] = []
        node = self._root
        for char in word:
            if char not in node.children:
                return False
            path.append((node, char))
            node = node.children[char]
        if not node.is_word:
            return False
        node.is_word = False
        node.weight = 0
        self._size -= 1
        # Walk back up, deleting any node that is now dead weight: it has
        # no children of its own and does not itself end a word.
        current = node
        for parent, char in reversed(path):
            if current.children or current.is_word:
                break
            del parent.children[char]
            current = parent
        return True

    def suggest(self, prefix: str, *, limit: int | None = None) -> list[str]:
        """Every word starting with ``prefix``, ranked by weight
        (descending), then alphabetically to break ties - never by
        whatever order they happened to be inserted in, which would make
        suggestions change for reasons a user can't see.
        """
        node = self._find(prefix)
        if node is None:
            return []
        matches = list(self._collect(node, prefix))
        matches.sort(key=lambda item: (-item[1], item[0]))
        words = [word for word, _weight in matches]
        return words[:limit] if limit is not None else words

    def _find(self, prefix: str) -> _Node | None:
        node = self._root
        for char in prefix:
            node = node.children.get(char)
            if node is None:
                return None
        return node

    def _collect(self, node: _Node, prefix: str):
        if node.is_word:
            yield prefix, node.weight
        for char, child in node.children.items():
            yield from self._collect(child, prefix + char)

    def words(self) -> list[str]:
        """Every word in the trie, alphabetically."""
        return sorted(word for word, _weight in self._collect(self._root, ""))
