"""A model that runs on this phone. What you ask stays here, and the network may be off."""

from src.agent.model import hosted
from src.agent.model.port import MAKERS
from src.data.store import setting


class Model(hosted.Model):
    here = True

    def __init__(self, maker, mine, folder, wait):
        super().__init__(maker, mine, folder, wait)
        self.address = setting(mine, f"model address {maker}") or MAKERS[maker].address
        self.name = self.name or "local"  # most programs that hold one model do not look at the name

    def longest(self):
        return 18  # slower than the network, and still inside the twenty seconds an answer may take
