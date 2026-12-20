from __future__ import annotations

import pytest

from prompt_toolkit.data_structures import Point
from prompt_toolkit.layout import InvalidLayoutError, Layout
from prompt_toolkit.layout.containers import HSplit, VSplit, Window
from prompt_toolkit.layout.controls import BufferControl, UIContent, UIControl
from prompt_toolkit.layout.mouse_handlers import MouseHandlers
from prompt_toolkit.layout.screen import Screen, WritePosition
from prompt_toolkit.layout.utils import explode_text_fragments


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


def test_horizontal_scroll_preserves_cached_fragments():
    lines = [
        explode_text_fragments([("", "a界bc")]),
        [("bold", "1234"), ("", "5")],
        [("", "x")],
    ]

    class CachedLines(UIControl):
        def create_content(self, width, height):
            return UIContent(
                get_line=lines.__getitem__,
                line_count=len(lines),
                cursor_position=Point(x=3, y=0),
            )

    window = Window(CachedLines())
    for _ in range(2):
        screen = Screen()
        window.write_to_screen(
            screen, MouseHandlers(), WritePosition(0, 0, 3, 3), "", False, None
        )

        # Scrolling two columns cuts through the wide character on the first
        # line, splits a styled fragment on the second and hides the third.
        rows = screen.data_buffer
        assert ["".join(rows[y][x].char for x in range(3)) for y in range(3)] == [
            " bc",
            "345",
            "   ",
        ]
        assert "bold" in rows[1][0].style
        assert window.render_info.cursor_position == Point(x=2, y=0)
