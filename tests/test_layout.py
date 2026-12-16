from __future__ import annotations

import pytest

from prompt_toolkit.data_structures import Point
from prompt_toolkit.layout import InvalidLayoutError, Layout
from prompt_toolkit.layout.containers import (
    Float,
    FloatContainer,
    HSplit,
    VSplit,
    Window,
    WritePosition,
)
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.layout.margins import Margin
from prompt_toolkit.layout.mouse_handlers import MouseHandlers
from prompt_toolkit.layout.screen import Screen
from prompt_toolkit.mouse_events import MouseButton, MouseEvent, MouseEventType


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


def test_float_mouse_handler_covers_margins() -> None:
    class FixedWidthMargin(Margin):
        def get_width(self, get_ui_content) -> int:
            return 2

        def create_margin(self, window_render_info, width, height):
            return [("", " " * width * height)]

    screen = Screen(initial_width=20, initial_height=5)
    mouse_handlers = MouseHandlers()
    main = Window(FormattedTextControl("main"), height=5)
    dialog = Window(
        FormattedTextControl("dlg"), height=1, left_margins=[FixedWidthMargin()]
    )
    container = FloatContainer(
        content=main,
        floats=[Float(dialog, left=2, top=1, width=8, height=1)],
    )
    container.write_to_screen(
        screen, mouse_handlers, WritePosition(0, 0, 20, 5), "", False, None
    )
    screen.draw_all_floats()

    main_handler = mouse_handlers.mouse_handlers[0][0]
    margin_handler = mouse_handlers.mouse_handlers[1][2]
    assert margin_handler is not main_handler
    event = MouseEvent(
        Point(2, 1), MouseEventType.MOUSE_DOWN, MouseButton.LEFT, frozenset()
    )
    assert margin_handler(event) is NotImplemented
