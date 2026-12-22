"""The three tests most people would write. Both versions pass them.

    python3 test_limiter.py
"""
import limiter
import limiter_fixed


def allows_five_tries(Limiter):
    door = Limiter()
    assert all(door.allow(second) for second in range(5))


def blocks_the_sixth(Limiter):
    door = Limiter()
    for second in range(5):
        door.allow(second)
    assert not door.allow(5)


def opens_again_a_minute_later(Limiter):
    door = Limiter()
    for second in range(6):
        door.allow(second)
    assert door.allow(65)


TESTS = [allows_five_tries, blocks_the_sixth, opens_again_a_minute_later]

if __name__ == "__main__":
    for module in (limiter, limiter_fixed):
        for test in TESTS:
            test(module.LoginLimiter)
            print(f"PASS  {module.__name__:14} {test.__name__}")
