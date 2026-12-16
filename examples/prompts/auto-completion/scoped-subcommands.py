#!/usr/bin/env python
"""
Switch the prompt and completions when entering a subcommand context.

Try `vlan 100`, `name NFS traffic`, `show`, then `exit`. Use Tab to complete
commands. The VLAN names are stored in memory; no network settings are changed.
"""

from prompt_toolkit import PromptSession
from prompt_toolkit.completion import DynamicCompleter, NestedCompleter


def main() -> None:
    names: dict[str, str] = {}
    vlan: str | None = None
    top_level = NestedCompleter.from_nested_dict({"vlan": None, "exit": None})
    in_vlan = NestedCompleter.from_nested_dict(
        {"name": None, "show": None, "exit": None}
    )

    session: PromptSession[str] = PromptSession(
        message=lambda: f"(vlan {vlan})> " if vlan is not None else "switch> ",
        completer=DynamicCompleter(lambda: in_vlan if vlan is not None else top_level),
        complete_while_typing=False,
    )

    while True:
        try:
            words = session.prompt().split()
        except (EOFError, KeyboardInterrupt):
            return

        match words:
            case []:
                continue
            case ["exit"]:
                if vlan is None:
                    return
                vlan = None
            case ["vlan", number] if vlan is None and number.isdecimal():
                vlan = number
            case ["name", *name] if vlan is not None and name:
                names[vlan] = " ".join(name)
            case ["show"] if vlan is not None:
                print(names.get(vlan, "(unnamed)"))
            case _:
                print(
                    "Commands: vlan NUMBER, exit"
                    if vlan is None
                    else "Commands: name TEXT, show, exit"
                )


if __name__ == "__main__":
    main()
