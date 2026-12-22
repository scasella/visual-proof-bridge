"""Login limiter: at most 5 password tries in any 60 seconds."""
from collections import deque

LIMIT = 5


class LoginLimiter:
    def __init__(self):
        self.recent = deque()

    def allow(self, now):
        """now: the time in seconds. True lets this try through."""
        while self.recent and now - self.recent[0] >= 60:
            self.recent.popleft()
        if len(self.recent) >= LIMIT:
            return False
        self.recent.append(now)
        return True
