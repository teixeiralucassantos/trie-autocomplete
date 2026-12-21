"""Prefix autocomplete over a trie: ranked suggestions, fuzzy lookup."""

from .fuzzy import fuzzy_search
from .trie import Trie, TrieError

__version__ = "0.1.0"

__all__ = ["Trie", "TrieError", "fuzzy_search"]
