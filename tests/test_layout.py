from __future__ import annotations

from io import StringIO

import pytest

from prompt_toolkit.application import Application
from prompt_toolkit.data_structures import Size
from prompt_toolkit.input import DummyInput
from prompt_toolkit.layout import InvalidLayoutError, Layout
from prompt_toolkit.layout.containers import HSplit, VSplit, Window
from prompt_toolkit.layout.controls import BufferControl, FormattedTextControl
from prompt_toolkit.output.vt100 import Vt100_Output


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


@pytest.fixture
def render_line():
    stdout = StringIO()
    output = Vt100_Output(stdout, lambda: Size(rows=2, columns=10))
    window = Window()
    app = Application(layout=Layout(window), input=DummyInput(), output=output)

    def render(text):
        stdout.seek(0)
        stdout.truncate()
        window.content = FormattedTextControl(text)
        app.renderer.render(app, app.layout)
        return stdout.getvalue()

    return render


@pytest.mark.parametrize("text", ["link", "界", "12345"])
def test_trailing_zero_width_escape(render_line, text):
    render_line("start")

    # Close the hyperlink immediately, even at the right edge of the screen.
    start = "\x1b]8;;https://example.com\x1b\\"
    end = "\x1b]8;;\x1b\\"
    line = [
        ("", "start"),
        ("[ZeroWidthEscape]", start),
        ("", text),
        ("[ZeroWidthEscape]", end),
    ]
    output = render_line(line)
    assert start in output
    assert text[-1] + end in output

    # An unchanged frame should not repeat the escape sequence.
    assert end not in render_line(line)


def test_adding_escape_after_trailing_spaces(render_line):
    # Only the escape changed. Move to its column without printing spaces.
    render_line("abc  ")
    marker = "\x1b]133;D\x07"
    output = render_line([("", "abc  "), ("[ZeroWidthEscape]", marker)])
    assert "\x1b[5C" + marker in output
