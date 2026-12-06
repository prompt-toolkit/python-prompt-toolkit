from __future__ import annotations

from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from prompt_toolkit.shortcuts.dialogs import input_dialog
from prompt_toolkit.validation import Validator


def _digits_only(text: str) -> bool:
    return text.isdigit()


def _run_input_dialog(keys: str, validator: Validator | None) -> str | None:
    with create_pipe_input() as inp:
        with create_app_session(input=inp, output=DummyOutput()):
            app = input_dialog(validator=validator)
            inp.send_text(keys)
            return app.run()


def test_input_dialog_ok_button_validates_input() -> None:
    validator = Validator.from_callable(_digits_only, error_message="digits only")

    # Type invalid text, Tab to the OK button and press it. Validation must
    # fail and the dialog must stay open with the focus back on the text field.
    # Ctrl-A and Ctrl-K then clear the field, "12" is typed and Enter accepts.
    keys = "abc\t\r" + "\x01\x0b" + "12\r\r"
    assert _run_input_dialog(keys, validator) == "12"


def test_input_dialog_ok_button_valid_input() -> None:
    validator = Validator.from_callable(_digits_only, error_message="digits only")
    assert _run_input_dialog("42\t\r", validator) == "42"


def test_input_dialog_without_validator() -> None:
    assert _run_input_dialog("abc\t\r", None) == "abc"
