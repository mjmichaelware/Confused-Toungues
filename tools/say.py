"""The sound of a pointed Hebrew word. The rule is written once, in the app, so the book and the app cannot say a word in two ways."""
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent.parent))
from src.lex.sound import say  # noqa: E402, F401
