from __future__ import annotations

from prompt_toolkit.document import Document
from prompt_toolkit.layout.controls import BufferControl
from prompt_toolkit.layout.processors import (
    ShowTrailingWhiteSpaceProcessor,
    TransformationInput,
)
from prompt_toolkit.styles import default_ui_style


def test_show_trailing_whitespace_uses_default_style():
    processor = ShowTrailingWhiteSpaceProcessor(get_char=lambda: ".")
    fragments = processor.apply_transformation(
        TransformationInput(
            buffer_control=BufferControl(),
            document=Document("a b  "),
            lineno=0,
            source_to_display=lambda i: i,
            fragments=[("", "a b  ")],
            width=80,
            height=1,
        )
    ).fragments

    assert "".join(text for _, text, *_ in fragments) == "a b.."

    attrs = default_ui_style().get_attrs_for_style_str(fragments[-1][0])
    assert attrs.color == "999999"
