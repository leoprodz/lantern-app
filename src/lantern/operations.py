"""Operations for the Worktable: eight named ways to read the same three sources.

An operation adds one short instruction block to the prompt. It changes how the model looks for the
pairing and what the question follows from. It never changes the rules: exact quotes, three
different passages, and the model does not write the maker's piece.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Operation:
    key: str
    name: str
    hint: str


OPERATIONS = (
    Operation("bring-together", "Bring together", "Pair two things from contexts that never meet."),
    Operation("contrast", "Contrast", "Show where the sources contradict or resist each other."),
    Operation("contaminate", "Contaminate", "Let the logic, rhythm or vocabulary of one source take over the other."),
    Operation("displace", "Displace", "Take a passage out of the setting that gives it its meaning and put it in the other world."),
    Operation("invert", "Invert", "Reverse the roles, the cause and effect, or the value judgment."),
    Operation("exaggerate", "Exaggerate", "Push one feature of the pairing until it breaks, and say where."),
    Operation("subtract", "Subtract", "Remove the element everything seems to depend on and see what remains."),
    Operation("estrange", "Estrange", "Describe the familiar passage as if seen for the first time by someone from the other world."),
)
BY_KEY = {op.key: op for op in OPERATIONS}


class UnknownOperation(ValueError):
    """The operation name is not one of the eight. The message is safe to show."""


def get(name) -> Operation:
    """Look up by key or by display name, ignoring case, spaces and hyphens."""
    if isinstance(name, str):
        flat = "".join(name.casefold().split()).replace("-", "")
        for op in OPERATIONS:
            if flat in (op.key.replace("-", ""), "".join(op.name.casefold().split())):
                return op
    raise UnknownOperation(
        "Unknown operation. Choose one of: " + ", ".join(op.key for op in OPERATIONS) + "."
    )


def prompt_block(name) -> str:
    """The instruction block added to the prompt for one operation."""
    op = get(name)
    return (
        f"OPERATION: {op.name}. {op.hint} "
        "Look for pairings that this operation makes visible, and let each question follow from it: "
        "the question must ask what the operation reveals or costs in the maker's own project. "
        "The operation is a way of reading the three sources, not a task to carry out on the maker's text. "
        "Do not apply it by rewriting anything. Every rule above still holds, and you still never write the maker's piece. "
        'Set "operation" in every card to the string ' + f'"{op.key}".'
    )


def listing() -> list[dict]:
    return [dict(key=op.key, name=op.name, hint=op.hint) for op in OPERATIONS]
