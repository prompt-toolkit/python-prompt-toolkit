from __future__ import annotations

from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.document import Document
from prompt_toolkit.history import InMemoryHistory


def test_auto_suggest_from_history_skips_exact_match():
    history = InMemoryHistory()
    history.append_string("hello world")
    # The most recent entry matches the input exactly. It has nothing to
    # suggest, so the older, longer entry should be used instead of
    # returning an empty suggestion.
    history.append_string("hello")

    suggestion = AutoSuggestFromHistory().get_suggestion(
        Buffer(history=history), Document("hello", 5)
    )

    assert suggestion is not None
    assert suggestion.text == " world"


def test_auto_suggest_from_history_exact_match_only():
    history = InMemoryHistory()
    history.append_string("hello")

    suggestion = AutoSuggestFromHistory().get_suggestion(
        Buffer(history=history), Document("hello", 5)
    )

    assert suggestion is None
