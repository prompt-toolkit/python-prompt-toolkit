from __future__ import annotations

from io import StringIO

import pytest

from prompt_toolkit.application import create_app_session
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.patch_stdout import StdoutProxy


class RecordingOutput(DummyOutput):
    def __init__(self) -> None:
        self.stream = StringIO()

    def write(self, data: str) -> None:
        self.stream.write(data)


@pytest.mark.parametrize("parts", [("partial",), ("one\ntw", "o"), ("line\n",)])
def test_close_flushes_buffer(parts: tuple[str, ...]) -> None:
    output = RecordingOutput()
    with create_app_session(output=output):
        with StdoutProxy() as proxy:
            for part in parts:
                proxy.write(part)
        proxy.close()

    assert output.stream.getvalue() == "".join(parts)


def test_close_after_exception() -> None:
    output = RecordingOutput()
    with create_app_session(output=output):
        with pytest.raises(RuntimeError, match="stop"):
            with StdoutProxy() as proxy:
                proxy.write("first")
                proxy.flush()
                proxy.write(" last")
                raise RuntimeError("stop")

    assert output.stream.getvalue() == "first last"
