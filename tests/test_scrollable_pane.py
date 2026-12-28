from __future__ import annotations

from prompt_toolkit.application import DummyApplication, set_app
from prompt_toolkit.layout import ScrollablePane, Window
from prompt_toolkit.layout.controls import FormattedTextControl
from prompt_toolkit.layout.mouse_handlers import MouseHandlers
from prompt_toolkit.layout.screen import Screen, WritePosition


def test_unfocused_pane_keeps_content_visible_after_resize() -> None:
    pane = ScrollablePane(Window(FormattedTextControl("a\nb\nc\nd")))
    pane.vertical_scroll = 2

    def render(height: int) -> str:
        screen = Screen()
        pane.write_to_screen(
            screen, MouseHandlers(), WritePosition(0, 0, 10, height), "", False, None
        )
        return "".join(screen.data_buffer[y][0].char for y in range(height))

    with set_app(DummyApplication()):
        assert render(2) == "cd"
        assert render(3) == "bcd"
        assert render(4) == "abcd"
