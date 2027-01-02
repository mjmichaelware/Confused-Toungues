"""Python reads this file before any program that has its folder on the path, so nothing the book starts can go out unseen. Used by tests/privacy_test.py."""

import http.client
import json
import os
import socket

LOG, MAKER = os.environ["SPY_LOG"], int(os.environ["SPY_MAKER"])
_connect, _look = socket.socket.connect, socket.getaddrinfo


def _note(what, where):
    with open(LOG, "a", encoding="utf-8") as out:
        out.write(json.dumps([what, str(where)]) + "\n")


def connect(line, where):
    here = not isinstance(where, tuple) or where[0] in ("127.0.0.1", "::1")
    if not here or where[1] == MAKER:
        _note("connect", where)
    if not here:
        raise OSError("The test has cut the network.")
    return _connect(line, where)


def look(name, *rest, **given):
    if name not in ("127.0.0.1", "localhost", None, ""):
        _note("look up", name)
        raise OSError("The test has cut the network.")
    return _look(name, *rest, **given)


def https(asked):
    """A safe line to a maker goes to the maker that the test plays, and is written down."""
    _note("https", asked.host)
    asked.sock = socket.create_connection(("127.0.0.1", MAKER))


socket.socket.connect, socket.getaddrinfo, http.client.HTTPSConnection.connect = connect, look, https
