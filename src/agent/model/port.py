"""The one door to a model. Every model answers the same three calls: ready, ask, stop. None is chosen until the person chooses."""

import importlib
import re
from dataclasses import dataclass

from src.data.store import setting

NONE = "none"
KEPT = "On a free plan the maker may read and keep what you send."


@dataclass(frozen=True)
class Maker:
    title: str
    file: str  # the adapter in this folder
    address: str  # everything before /chat/completions
    needs_key: bool
    free: bool
    says: str


MAKERS = {  # switching takes one line: a maker whose address has the same shape needs nothing else
    "local": Maker("On this phone", "local", "http://127.0.0.1:8080/v1", False, True, "A small model that you run on this phone yourself, such as llama.cpp. Nothing leaves the phone. It is slow and makes the phone warm."),
    "gemini": Maker("Google Gemini", "hosted", "https://generativelanguage.googleapis.com/v1beta/openai", True, True, f"Goes over the network to Google. {KEPT}"),
    "groq": Maker("Groq", "hosted", "https://api.groq.com/openai/v1", True, True, f"Goes over the network to Groq. {KEPT}"),
    "mistral": Maker("Mistral", "hosted", "https://api.mistral.ai/v1", True, True, f"Goes over the network to Mistral. {KEPT}"),
    "openrouter": Maker("OpenRouter", "hosted", "https://openrouter.ai/api/v1", True, True, f"Goes over the network to OpenRouter, which passes it on to others. {KEPT} Only its models marked free cost nothing."),
}


def proper(maker, address):
    """Nothing when a model of this maker may live at this address, or ValueError. A hosted maker has one address; a local one never leaves the phone."""
    if MAKERS[maker].file != "local":
        raise ValueError("The address of this maker cannot be changed.")
    if address and not re.fullmatch(r"http://(?:127\.0\.0\.1|localhost)(?::\d{2,5})?(?:/[\w./-]*)?", address):
        raise ValueError("A model on this phone has an address like http://127.0.0.1:8080/v1")


def chosen(mine):
    """The name of the maker the person chose, or none."""
    name = setting(mine, "model", NONE)
    return name if name in MAKERS else NONE


def model(mine, folder, wait, name=None):
    """The adapter for that choice, or for the maker named. wait runs another program and can be broken off at any moment; the kernel has one."""
    name = name or chosen(mine)
    file = MAKERS[name].file if name != NONE else "null"
    return importlib.import_module(f"src.agent.model.{file}").Model(name, mine, folder, wait)
