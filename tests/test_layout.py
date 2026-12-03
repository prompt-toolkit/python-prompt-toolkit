from __future__ import annotations

import asyncio

import pytest

from prompt_toolkit.application import Application
from prompt_toolkit.application.current import set_app
from prompt_toolkit.buffer import Buffer
from prompt_toolkit.data_structures import Point
from prompt_toolkit.document import Document
from prompt_toolkit.input import DummyInput
from prompt_toolkit.layout import InvalidLayoutError, Layout
from prompt_toolkit.layout.containers import HSplit, VSplit, Window
from prompt_toolkit.layout.controls import BufferControl
from prompt_toolkit.layout.mouse_handlers import MouseHandlers
from prompt_toolkit.layout.screen import Screen, WritePosition
from prompt_toolkit.output import DummyOutput


def test_layout_class():
    c1 = BufferControl()
    c2 = BufferControl()
    c3 = BufferControl()
    win1 = Window(content=c1)
    win2 = Window(content=c2)
    win3 = Window(content=c3)

    layout = Layout(container=VSplit([HSplit([win1, win2]), win3]))

    # Listing of windows/controls.
    assert list(layout.find_all_windows()) == [win1, win2, win3]
    assert list(layout.find_all_controls()) == [c1, c2, c3]

    # Focusing something.
    layout.focus(c1)
    assert layout.has_focus(c1)
    assert layout.has_focus(win1)
    assert layout.current_control == c1
    assert layout.previous_control == c1

    layout.focus(c2)
    assert layout.has_focus(c2)
    assert layout.has_focus(win2)
    assert layout.current_control == c2
    assert layout.previous_control == c1

    layout.focus(win3)
    assert layout.has_focus(c3)
    assert layout.has_focus(win3)
    assert layout.current_control == c3
    assert layout.previous_control == c2

    # Pop focus. This should focus the previous control again.
    layout.focus_last()
    assert layout.has_focus(c2)
    assert layout.has_focus(win2)
    assert layout.current_control == c2
    assert layout.previous_control == c1


def test_create_invalid_layout():
    with pytest.raises(InvalidLayoutError):
        Layout(HSplit([]))


@pytest.mark.parametrize(
    ("text", "cursor", "prefix", "expected_column"),
    [
        ("abcd ef", 4, "", 0),
        ("abcd", 4, "", 0),
        ("abc界!", 3, "", 0),
        ("abcde", 2, "| ", 2),
    ],
)
def test_wrapped_cursor_stays_in_single_row_window(
    text: str, cursor: int, prefix: str, expected_column: int
) -> None:
    buffer = Buffer(document=Document(text, cursor_position=cursor))
    window = Window(
        content=BufferControl(buffer=buffer),
        wrap_lines=True,
        get_line_prefix=(lambda *_: prefix) if prefix else None,
    )
    app = Application(layout=Layout(window), input=DummyInput(), output=DummyOutput())
    screen = Screen()

    async def render() -> None:
        with set_app(app):
            window.write_to_screen(
                screen,
                MouseHandlers(),
                WritePosition(xpos=0, ypos=1, width=4, height=1),
                parent_style="",
                erase_bg=False,
                z_index=None,
            )
        await app.cancel_and_wait_for_background_tasks()

    asyncio.run(render())
    assert screen.get_cursor_position(window) == Point(x=expected_column, y=1)
