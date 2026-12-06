import importlib
import io
from types import SimpleNamespace

import pytest


@pytest.fixture
def flush_stdout(monkeypatch):
    module = importlib.import_module("prompt_toolkit.output.flush_stdout")
    monkeypatch.setattr(module, "sys", SimpleNamespace(platform="linux"))
    return module.flush_stdout


@pytest.mark.parametrize("error", [KeyboardInterrupt, SystemExit])
def test_flush_stdout_propagates_interrupts(flush_stdout, error):
    class InterruptedOutput(io.StringIO):
        def fileno(self):
            raise error()

    output = InterruptedOutput()
    with pytest.raises(error):
        flush_stdout(output, "text")
    assert output.getvalue() == ""


def test_flush_stdout_falls_back_without_a_file_descriptor(flush_stdout):
    output = io.StringIO()
    flush_stdout(output, "text")
    assert output.getvalue() == "text"
