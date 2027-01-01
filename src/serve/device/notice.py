"""One quiet line. Off until the switch is on. Never at night."""


def send(text, hour, enabled=False):
    if not enabled:
        return False
    if hour < 7 or hour >= 21:
        return False
    return bool(text)
