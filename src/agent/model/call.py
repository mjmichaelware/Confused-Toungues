"""One question to one address, in a program of its own, so that the stop button can end it at once: python3 -m src.agent.model.call. What to send comes in on its input, and the key with it, so that no list of running programs shows either."""

import json
import sys
import urllib.error
import urllib.request

SAYS = {400: "The model did not understand the request. Check the name of the model in the settings.", 401: "The maker did not accept the key.", 403: "The maker did not accept the key.",
        404: "The maker has no model of this name.", 429: "The free amount for now is used up. It comes back by itself."}
LARGEST = 400000


class Straight(urllib.request.HTTPRedirectHandler):
    """A maker that sends the question on to another address does not get it there."""

    def redirect_request(self, *_):
        return None


def fetch(given):
    """{text} or {names} or {problem}"""
    body = json.dumps(given["body"]).encode() if given.get("body") else None
    ask = urllib.request.Request(given["address"], body, {"Content-Type": "application/json", "Accept": "application/json"} | ({"Authorization": "Bearer " + given["key"]} if given.get("key") else {}))
    handlers = [Straight] + [urllib.request.ProxyHandler({})] * bool(given.get("here"))  # an address on this phone never goes by way of another
    try:
        with urllib.request.build_opener(*handlers).open(ask, timeout=given["longest"]) as got:
            found = json.loads(got.read(LARGEST))
    except urllib.error.HTTPError as err:
        return {"problem": SAYS.get(err.code, f"The maker answered with fault {err.code}.")}
    except (OSError, ValueError):
        return {"problem": "The model could not be reached."}
    try:
        if "body" in given:
            return {"text": str(found["choices"][0]["message"]["content"] or "")}
        return {"names": sorted(str(m["id"]).removeprefix("models/") for m in found["data"])}
    except (KeyError, IndexError, TypeError):
        return {"problem": "The model answered in a shape the book does not know."}


if __name__ == "__main__":
    json.dump(fetch(json.load(sys.stdin)), sys.stdout)
