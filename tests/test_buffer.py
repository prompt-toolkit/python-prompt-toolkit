from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest

from prompt_toolkit.buffer import Buffer
from prompt_toolkit.completion import WordCompleter
from prompt_toolkit.key_binding.bindings.completion import generate_completions


@pytest.fixture
def _buffer():
    buff = Buffer()
    return buff


def test_initial(_buffer):
    assert _buffer.text == ""
    assert _buffer.cursor_position == 0


def test_insert_text(_buffer):
    _buffer.insert_text("some_text")
    assert _buffer.text == "some_text"
    assert _buffer.cursor_position == len("some_text")


def test_cursor_movement(_buffer):
    _buffer.insert_text("some_text")
    _buffer.cursor_left()
    _buffer.cursor_left()
    _buffer.cursor_left()
    _buffer.cursor_right()
    _buffer.insert_text("A")

    assert _buffer.text == "some_teAxt"
    assert _buffer.cursor_position == len("some_teA")


def test_backspace(_buffer):
    _buffer.insert_text("some_text")
    _buffer.cursor_left()
    _buffer.cursor_left()
    _buffer.delete_before_cursor()

    assert _buffer.text == "some_txt"
    assert _buffer.cursor_position == len("some_t")


def test_cursor_up(_buffer):
    # Cursor up to a line thats longer.
    _buffer.insert_text("long line1\nline2")
    _buffer.cursor_up()

    assert _buffer.document.cursor_position == 5

    # Going up when already at the top.
    _buffer.cursor_up()
    assert _buffer.document.cursor_position == 5

    # Going up to a line that's shorter.
    _buffer.reset()
    _buffer.insert_text("line1\nlong line2")

    _buffer.cursor_up()
    assert _buffer.document.cursor_position == 5


def test_cursor_down(_buffer):
    _buffer.insert_text("line1\nline2")
    _buffer.cursor_position = 3

    # Normally going down
    _buffer.cursor_down()
    assert _buffer.document.cursor_position == len("line1\nlin")

    # Going down to a line that's shorter.
    _buffer.reset()
    _buffer.insert_text("long line1\na\nb")
    _buffer.cursor_position = 3

    _buffer.cursor_down()
    assert _buffer.document.cursor_position == len("long line1\na")


def test_join_next_line(_buffer):
    _buffer.insert_text("line1\nline2\nline3")
    _buffer.cursor_up()
    _buffer.join_next_line()

    assert _buffer.text == "line1\nline2 line3"

    # Test when there is no '\n' in the text
    _buffer.reset()
    _buffer.insert_text("line1")
    _buffer.cursor_position = 0
    _buffer.join_next_line()

    assert _buffer.text == "line1"


def test_newline(_buffer):
    _buffer.insert_text("hello world")
    _buffer.newline()

    assert _buffer.text == "hello world\n"


def test_swap_characters_before_cursor(_buffer):
    _buffer.insert_text("hello world")
    _buffer.cursor_left()
    _buffer.cursor_left()
    _buffer.swap_characters_before_cursor()

    assert _buffer.text == "hello wrold"


@pytest.mark.parametrize("complete_while_typing", [True, False])
def test_tab_inserts_common_part_before_cycling(complete_while_typing):
    async def run():
        buffer = Buffer(
            completer=WordCompleter(["apple", "apply"]),
            complete_while_typing=complete_while_typing,
        )
        event = SimpleNamespace(current_buffer=buffer)
        buffer.insert_text("a")
        await asyncio.sleep(0)  # Let the synchronous WordCompleter finish.
        assert (buffer.complete_state is not None) == complete_while_typing

        for expected in ["appl", "apple", "apply", "appl", "apple"]:
            generate_completions(event)
            await asyncio.sleep(0)
            assert buffer.text == expected

    asyncio.run(run())


@pytest.mark.parametrize("prefix", ["a", "appl"])
def test_tab_navigates_automatic_completions(prefix):
    async def run():
        buffer = Buffer(
            completer=WordCompleter(["apple", "apply"]),
            complete_while_typing=True,
        )
        buffer.insert_text(prefix)
        await asyncio.sleep(0)

        if prefix == "a":
            # Navigation already started, even after wrapping to the original text.
            buffer.complete_previous()
            buffer.complete_next()

        generate_completions(SimpleNamespace(current_buffer=buffer))
        assert buffer.text == "apple"

    asyncio.run(run())
