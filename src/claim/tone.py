"""The voice of the book is flat. It states what the words say; it does not sneer, boast, preach, or call two verses the same."""

import re

SNEER = r"stupid\w*|idiot\w*|dumb|ignoran\w+|nonsense|ridiculous\w*|laughabl\w+|silly|absurd|obviously|of course|everyone knows|simply wrong|lazy readers?|foolish people|brainwash\w*|so-called"
BOAST = r"far superior|better than (?:every|any) other|nobody else (?:does|has done|shows|tells)|no other (?:book|app|site)|finally proves?|proves once and for all|undeniabl[ey]|the only true|we alone"
PREACH = r"God wants you|God is telling|God says to you|God told (?:me|us)|you must believe|you should believe|repent now|the truth is that God|what God really means"
CHURCH = (r"justification|sanctification|propitiation|atonement|soteriolog\w+|eschatolog\w+|hermeneutic\w*|exege\w+|ontolog\w+|incarnat\w+|hypostas\w+|typolog\w+|pericope|salvific|"
          r"paradigm|theophan\w+|lexeme|semantic\w*|morpholog\w+|syntax|syntactic\w*|intertextual\w*|canonical|patristic|redact\w+|consubstantia\w+")
SAME = r"means? the same|same meaning|says? the same thing|copied from|borrowed from|plagiari\w+|proves? that .* (?:wrote|knew)"
QUOTED = re.compile(r'"[^"]*"')


def _hits(pattern, text):
    return [m[0] for m in re.finditer(rf"\b(?:{pattern})\b", text, re.I)]


def sneers(text):
    """Insults alone. What people say may preach or boast; the book still does not pass on an insult."""
    return _hits(SNEER, QUOTED.sub("", text))


def voice(text):
    """Sneers, boasts and lines that speak for God. Words inside quotation marks are somebody else's and may stand."""
    line = QUOTED.sub("", text)
    return _hits(SNEER, line) + _hits(BOAST, line) + _hits(PREACH, line)


def college(text):
    """Church and college words in a line meant for a neighbor."""
    return _hits(CHURCH, text)


def sameness(text):
    """Words that turn a tie between two verses into a claim about what they mean or who copied whom."""
    return _hits(SAME, QUOTED.sub("", text))
