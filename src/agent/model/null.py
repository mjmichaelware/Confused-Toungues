"""No model. This is the normal state of the book, and not a fault."""


class Model:
    title = ""

    def __init__(self, *_):
        pass

    def ready(self):
        """Why it cannot be asked, or an empty text when it can."""
        return "No model is chosen, and none is needed."

    def ask(self, text):
        return ""

    def stop(self):
        pass
