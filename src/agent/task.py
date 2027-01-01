"""A task that is safe to do twice."""


class Task:
    def __init__(self, name, is_done, do, check):
        self.name = name
        self.is_done = is_done
        self.do = do
        self.check = check

    def run(self, data):
        if not self.is_done(data):
            self.do(data)
        if not self.check(data):
            raise RuntimeError(f"{self.name} did not hold")
