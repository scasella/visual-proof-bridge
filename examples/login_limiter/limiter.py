"""Login limiter: at most 5 password tries a minute."""
LIMIT = 5


class LoginLimiter:
    def __init__(self):
        self.minute, self.tries = None, 0

    def allow(self, now):
        """now: the time in seconds. True lets this try through."""
        minute = now // 60
        if minute != self.minute:
            self.minute, self.tries = minute, 0
        if self.tries >= LIMIT:
            return False
        self.tries += 1
        return True
