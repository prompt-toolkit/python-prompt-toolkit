from __future__ import annotations

import pytest

from prompt_toolkit.formatted_text import fragment_list_to_text
from prompt_toolkit.layout import Dimension, Window, to_container, to_window
from prompt_toolkit.layout.mouse_handlers import MouseHandlers
from prompt_toolkit.layout.screen import Screen, WritePosition
from prompt_toolkit.widgets import Button, Frame


def _to_text(button: Button) -> str:
    control = to_window(button).content
    return fragment_list_to_text(control.text())


def test_default_button():
    button = Button("Exit")
    assert _to_text(button) == "<   Exit   >"


def test_custom_button():
    button = Button("Exit", left_symbol="[", right_symbol="]")
    assert _to_text(button) == "[   Exit   ]"


@pytest.mark.parametrize(
    "body_width, title, frame_width, top, middle, bottom",
    [
        (3, "", None, "┌───┐", "│xxx│", "└───┘"),
        (3, "A", None, "┌| A |┐", "│xxx  │", "└─────┘"),
        (3, "", 8, "┌──────┐", "│xxx   │", "└──────┘"),
        (3, "", Dimension(weight=0, max=8), "┌──────┐", "│xxx   │", "└──────┘"),
        (Dimension(min=3, max=3, weight=0), "", None, "┌───┐", "│xxx│", "└───┘"),
        (None, "", None, "┌──────────┐", "│xxxxxxxxxx│", "└──────────┘"),
    ],
    ids=[
        "fixed",
        "wide-title",
        "explicit",
        "zero-frame-weight",
        "zero-body-weight",
        "flexible",
    ],
)
def test_frame_width(body_width, title, frame_width, top, middle, bottom):
    body = Window(width=body_width, height=2, char="x")
    frame = Frame(body, title=title, width=frame_width)
    screen = Screen()
    to_container(frame).write_to_screen(
        screen, MouseHandlers(), WritePosition(0, 0, 12, 4), "", True, None
    )

    rows = [
        "".join(screen.data_buffer[y][x].char for x in range(12)).rstrip()
        for y in range(4)
    ]
    assert rows == [top, middle, middle, bottom]
