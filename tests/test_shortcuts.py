from __future__ import annotations

import pytest

from prompt_toolkit.data_structures import Size
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.shortcuts import PromptSession, print_container
from prompt_toolkit.shortcuts.prompt import _split_multiline_prompt
from prompt_toolkit.widgets import Frame, TextArea


def test_split_multiline_prompt():
    # Test 1: no newlines:
    tokens = [("class:testclass", "ab")]
    has_before_tokens, before, first_input_line = _split_multiline_prompt(
        lambda: tokens
    )
    assert has_before_tokens() is False
    assert before() == []
    assert first_input_line() == [
        ("class:testclass", "a"),
        ("class:testclass", "b"),
    ]

    # Test 1: multiple lines.
    tokens = [("class:testclass", "ab\ncd\nef")]
    has_before_tokens, before, first_input_line = _split_multiline_prompt(
        lambda: tokens
    )
    assert has_before_tokens() is True
    assert before() == [
        ("class:testclass", "a"),
        ("class:testclass", "b"),
        ("class:testclass", "\n"),
        ("class:testclass", "c"),
        ("class:testclass", "d"),
    ]
    assert first_input_line() == [
        ("class:testclass", "e"),
        ("class:testclass", "f"),
    ]

    # Edge case 1: starting with a newline.
    tokens = [("class:testclass", "\nab")]
    has_before_tokens, before, first_input_line = _split_multiline_prompt(
        lambda: tokens
    )
    assert has_before_tokens() is True
    assert before() == []
    assert first_input_line() == [("class:testclass", "a"), ("class:testclass", "b")]

    # Edge case 2: starting with two newlines.
    tokens = [("class:testclass", "\n\nab")]
    has_before_tokens, before, first_input_line = _split_multiline_prompt(
        lambda: tokens
    )
    assert has_before_tokens() is True
    assert before() == [("class:testclass", "\n")]
    assert first_input_line() == [("class:testclass", "a"), ("class:testclass", "b")]


@pytest.mark.parametrize(
    ("wrap_lines", "expected"),
    [
        (True, ["abcde", "fghij", "k", "> xy"]),
        (False, ["abcde", "> xy"]),
    ],
)
def test_multiline_prompt_wraps_text_before_input(wrap_lines, expected):
    class NarrowOutput(DummyOutput):
        def get_size(self) -> Size:
            return Size(rows=12, columns=5)

    frames = []

    def capture_frame(app):
        screen = app.renderer.last_rendered_screen
        if screen is not None:
            frames.append(
                [
                    "".join(screen.data_buffer[y][x].char for x in range(5)).rstrip()
                    for y in range(screen.height)
                ]
            )

    with create_pipe_input() as inp:
        session = PromptSession(
            "abcdefghijk\n> ", input=inp, output=NarrowOutput(), wrap_lines=wrap_lines
        )
        session.app.after_render += capture_frame
        inp.send_text("\r")
        assert session.prompt(default="xy") == "xy"

    assert [row for row in frames[0] if row] == expected


def test_print_container(tmpdir):
    # Call `print_container`, render to a dummy file.
    f = tmpdir.join("output")
    with open(f, "w") as fd:
        print_container(Frame(TextArea(text="Hello world!\n"), title="Title"), file=fd)

    # Verify rendered output.
    with open(f) as fd:
        text = fd.read()
        assert "Hello world" in text
        assert "Title" in text
