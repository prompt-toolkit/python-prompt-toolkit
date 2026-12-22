from __future__ import annotations

import asyncio

import pytest

from prompt_toolkit.application import Application
from prompt_toolkit.data_structures import Size
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.layout import Layout
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.widgets import MenuContainer, MenuItem, TextArea


@pytest.mark.parametrize("size", [Size(rows=24, columns=80), Size(rows=9, columns=26)])
def test_menu_cursor_follows_keyboard_selection(size: Size) -> None:
    class SizedOutput(DummyOutput):
        def get_size(self) -> Size:
            return size

    async def run() -> None:
        body = TextArea(text="body")
        menu = MenuContainer(
            body,
            [
                MenuItem("File"),
                MenuItem(
                    "編集",
                    children=[
                        MenuItem(
                            "Options",
                            children=[
                                MenuItem(
                                    "縮尺",
                                    children=[MenuItem("Small"), MenuItem("Large")],
                                ),
                                MenuItem("Brush"),
                            ],
                        ),
                        MenuItem("Undo"),
                    ],
                ),
            ],
        )
        layout = Layout(menu, focused_element=body)
        layout.focus(menu.window)
        renders: asyncio.Queue[None] = asyncio.Queue()

        with create_pipe_input() as inp:
            app: Application[None] = Application(
                input=inp,
                output=SizedOutput(),
                layout=layout,
                full_screen=True,
                after_render=lambda _: renders.put_nowait(None),
            )
            task = asyncio.create_task(app.run_async())

            async def check(label: str, *, in_menu: bool = True) -> None:
                await asyncio.wait_for(renders.get(), timeout=5)
                screen = app.renderer.last_rendered_screen
                assert screen is not None
                position = screen.get_cursor_position(layout.current_window)
                assert screen.data_buffer[position.y][position.x].char == label[0]
                assert screen.show_cursor == (not in_menu)

            try:
                await check("File")
                for keys, label in (
                    ("\x1b[C", "編集"),  # Right to a different top-level label.
                    ("\x1b[B", "Options"),  # Down into its menu.
                    ("\x1b[C", "縮尺"),  # Right into a nested menu.
                    ("\x1b[C", "Small"),
                    ("\x1b[B", "Large"),
                    ("\x1b[D", "縮尺"),  # Left returns to the parent label.
                    ("\x1b[B", "Brush"),
                    ("\x1b[D", "Options"),
                    ("\x1b[B", "Undo"),
                    ("\x1b[D", "編集"),
                ):
                    inp.send_text(keys)
                    await check(label)
                inp.send_text("\x07")  # Ctrl-G returns to the body.
                await check("body", in_menu=False)
            finally:
                app.exit()
                await task

    asyncio.run(run())
