from __future__ import annotations

from prompt_toolkit.shortcuts import print_container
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


def test_prompt_frame_does_not_extend_to_bottom():
    # With `show_frame`, the frame should only be as high as its content, not
    # extend to the bottom of the terminal. (The renderer reports 24 available
    # rows below the cursor through the CPR response.)
    from io import StringIO

    from prompt_toolkit.data_structures import Size
    from prompt_toolkit.input import create_pipe_input
    from prompt_toolkit.output.vt100 import Vt100_Output
    from prompt_toolkit.shortcuts import PromptSession

    stdout = StringIO()
    output = Vt100_Output(
        stdout, lambda: Size(rows=24, columns=80), term="xterm", enable_cpr=True
    )

    with create_pipe_input() as inp:
        session = PromptSession("> ", show_frame=True, input=inp, output=output)

        def type_when_rendered():
            # Type once the interface has been rendered with the height
            # reported through CPR.
            renderer = session.app.renderer
            screen = renderer.last_rendered_screen
            if renderer.height_is_known and screen is not None and screen.height == 24:
                inp.send_text("hello\r")
            else:
                session.app.loop.call_later(0.01, type_when_rendered)

        def pre_run():
            # Answer the CPR request: the cursor is in the first row.
            inp.send_text("\x1b[1;1R")
            type_when_rendered()

        result = session.prompt(pre_run=pre_run)

    assert result == "hello"
    # One line of input gives one row with the two vertical borders, drawn
    # while editing and again when done. An extended frame would draw 22 rows.
    assert stdout.getvalue().count("\u2502") <= 4
