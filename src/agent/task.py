"""The shape of a job. Each can be done twice with the same end, because it first looks whether it is done."""

import json
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Task:
    name: str  # which maker builds it again after a stop
    given: str  # what it is for, such as a date
    kind: str  # the permission it needs
    plan: str  # one line for a person
    touches: tuple  # what it may change: table:setting, file:copies
    done: Callable[[], bool]
    do: Callable[[], str]  # returns one line that says what came of it

    def note(self):
        """What the log needs to build it again."""
        return json.dumps([self.name, self.given])
