from __future__ import annotations

from prompt_toolkit.application import Application, set_app
from prompt_toolkit.formatted_text import fragment_list_to_text
from prompt_toolkit.input import DummyInput
from prompt_toolkit.layout import HSplit, Layout, to_window
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.styles import Style
from prompt_toolkit.utils import to_str
from prompt_toolkit.widgets import Button, CheckboxList, RadioList


def _to_text(button: Button) -> str:
    control = to_window(button).content
    return fragment_list_to_text(control.text())


def test_default_button():
    button = Button("Exit")
    assert _to_text(button) == "<   Exit   >"


def test_custom_button():
    button = Button("Exit", left_symbol="[", right_symbol="]")
    assert _to_text(button) == "[   Exit   ]"


def test_dialog_list_focus_style():
    radios = RadioList([(1, "One")])
    checks = CheckboxList([(1, "One")], container_style="class:custom")
    layout = Layout(HSplit([radios, checks]), focused_element=radios)
    app = Application(layout=layout, input=DummyInput(), output=DummyOutput())
    style = Style.from_dict({"radio-list focused": "reverse", "custom focused": "bold"})

    with set_app(app):
        assert style.get_attrs_for_style_str(to_str(radios.window.style)).reverse
        assert not style.get_attrs_for_style_str(to_str(checks.window.style)).bold

        layout.focus(checks)
        assert not style.get_attrs_for_style_str(to_str(radios.window.style)).reverse
        assert style.get_attrs_for_style_str(to_str(checks.window.style)).bold
