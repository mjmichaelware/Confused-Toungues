"""A model over the network, from any maker in the table of port.py. They share one shape of question, so one file serves them all."""

import json
import sys
from pathlib import Path

from src.agent import permit
from src.agent.model.port import MAKERS
from src.data.store import setting
from src.serve import settings

ROOT = Path(__file__).resolve().parents[3]
LONGEST, WORDS = 15, 400  # seconds, and how long its answer may be


class Problem(Exception):
    """The model gave no answer, with the reason in words."""


class Model:
    here = False  # not on this phone

    def __init__(self, maker, mine, folder, wait):
        self.maker, self.mine, self.wait = maker, mine, wait
        self.title, self.name = MAKERS[maker].title, setting(mine, f"model name {maker}")
        self.address = MAKERS[maker].address
        self.key = settings.key(folder, maker)

    def ready(self):
        """Why it cannot be asked, or an empty text when it can. Nothing is sent to find out."""
        if MAKERS[self.maker].needs_key and not self.key:
            return f"{self.title} needs a key. Put it in under Settings."
        if not self.name:
            return f"Choose which model of {self.title} to ask, under Settings."
        return ""

    def _call(self, path, longest, body=None):
        given = {"address": self.address + path, "key": self.key, "longest": longest, "here": self.here} | ({"body": body} if body else {})
        try:
            said = self.wait([sys.executable, "-m", "src.agent.model.call"], longest + 2, json.dumps(given), cwd=ROOT).stdout
        except TimeoutError as err:
            raise Problem(f"{self.title} took longer than {longest} seconds.") from err
        found = json.loads(said) if said else {"problem": "The model could not be reached."}
        if "problem" in found:
            raise Problem(found["problem"])
        return found

    def ask(self, text):
        """What the model wrote. Refused when the person has not said yes to sending to this maker."""
        if not self.here:
            permit.check(self.mine, "send", self.maker)
        return self._call("/chat/completions", self.longest(), {"model": self.name, "messages": [{"role": "user", "content": text}], "max_tokens": WORDS, "temperature": 0})["text"]

    def longest(self):
        return LONGEST

    def names(self):
        """The models this maker offers, for the person to pick from. Sends the key and nothing of theirs."""
        return self._call("/models", LONGEST)["names"]

    def stop(self):
        """Nothing stays open between two questions. One that is running ends with the kernel's stop, which kills its program."""
