"""The 37 small programs used in the trial. Each one has: what its owner promised, the code, tests that pass,
a hidden grader, a fix that is known to work, and a kind. 32 have one bug that their own tests miss. 5 have none.

Kinds, in the order they were written:
  dev    written first, and used to see where the old prompt fell short
  held   written at the same time and kept aside
  hard   the promise breaks through repeated use, or where two rules meet
  big    60 to 90 lines, and the bug needs two features to meet
  loop   each call looks right alone; it goes wrong once the code is fed its own results for a while
  late   the code throws away something it will need later, so a check can wrongly excuse it
"""
import itertools, random
from datetime import date, datetime, timedelta, timezone

T = {}
def task(name, split, promise, code, tests, fix, unit="case"):
    def deco(grade): T[name] = dict(split=split, promise=promise, code=code.strip() + "\n", tests=tests.strip() + "\n", fix=(fix or code).strip() + "\n", clean=fix is None, grade=grade, unit=unit); return grade
    return deco

# ------------------------------------------------------------------ development set
@task("sliding", "dev", "Each API key may make at most 10 requests in any 60 seconds.", '''
"""API limit: at most 10 requests in any 60 seconds, for one key."""
LIMIT, WINDOW = 10, 60


class ApiLimit:
    def __init__(self):
        self.window, self.current, self.previous = 0, 0, 0

    def allow(self, now):
        """now: the time in seconds. True lets this request through."""
        window = int(now // WINDOW)
        if window != self.window:
            self.previous = self.current if window == self.window + 1 else 0
            self.window, self.current = window, 0
        # slide smoothly from the last window into this one, so nobody can double up at the edge
        still_counts = 1 - (now % WINDOW) / WINDOW
        if self.previous * still_counts + self.current >= LIMIT:
            return False
        self.current += 1
        return True
''', '''
from limit import ApiLimit

def test_allows_ten():
    a = ApiLimit(); assert all(a.allow(100 + i) for i in range(10))

def test_blocks_the_eleventh():
    a = ApiLimit(); [a.allow(100) for _ in range(10)]; assert not a.allow(101)

def test_no_doubling_up_at_the_minute():
    a = ApiLimit(); [a.allow(59) for _ in range(10)]; assert not a.allow(60)
''', '''
from collections import deque
class ApiLimit:
    def __init__(self): self.r = deque()
    def allow(self, now):
        while self.r and now - self.r[0] >= 60: self.r.popleft()
        if len(self.r) >= 10: return False
        self.r.append(now); return True
''', "timing")
def g(m):
    rng = random.Random(1)
    for k in range(1500):
        a = m.ApiLimit(); t0 = rng.choice([0, 30, 55, 59, 100]); n = rng.randrange(12, 60); span = rng.choice([20, 70, 130, 200])
        ts = sorted(t0 + rng.random() * span for _ in range(n)) if k % 3 else sorted([t0 + 59 - t0 % 60 + rng.random() * .5 for _ in range(12)] + [t0 - t0 % 60 + 60 + rng.random() * 59 for _ in range(30)])
        ok = [t for t in ts if a.allow(t)]
        for t in ok:
            c = sum(t <= u < t + 60 - 1e-6 for u in ok)
            if c > 10: return f"{c} got through in 60 s"
    a = m.ApiLimit()
    if sum(a.allow(1000 + 7 * i) for i in range(50)) < 50: return "blocks someone well under the limit"

@task("bucket", "dev", "This is a token bucket: a client can send up to 10 requests at once, and it refills steadily at 2 a second. A client with a token to spend must never be refused.", '''
"""Token bucket: bursts of up to 10, refilled steadily at 2 tokens a second."""
CAPACITY, RATE = 10, 2


class Bucket:
    def __init__(self, now=0):
        self.tokens, self.last = CAPACITY, now

    def allow(self, now):
        """now: the time in seconds. True lets this request through and spends a token."""
        refill = int((now - self.last) * RATE)      # whole tokens only
        self.tokens = min(CAPACITY, self.tokens + refill)
        self.last = now
        if self.tokens < 1:
            return False
        self.tokens -= 1
        return True
''', '''
from bucket import Bucket

def test_burst_of_ten_then_stop():
    b = Bucket(); assert [b.allow(0) for _ in range(11)] == [True] * 10 + [False]

def test_refills_two_a_second():
    b = Bucket(); [b.allow(0) for _ in range(10)]; assert [b.allow(1) for _ in range(3)] == [True, True, False]

def test_steady_client_is_never_refused():
    b = Bucket(); assert all(b.allow(i * 0.5) for i in range(200))
''', '''
class Bucket:
    def __init__(self, now=0): self.tokens, self.last = 10.0, now
    def allow(self, now):
        self.tokens = min(10.0, self.tokens + (now - self.last) * 2); self.last = now
        if self.tokens < 1 - 1e-9: return False
        self.tokens -= 1; return True
''', "timing")
def g(m):
    rng = random.Random(2)
    for _ in range(1200):
        b = m.Bucket(); ideal, last, t = 10.0, 0, 0
        for _ in range(80):
            t = round(t + rng.choice([.1, .2, .3, .4, .6, .7, .9, 1.3]), 3); ideal = min(10, ideal + (t - last) * 2); last = t
            ok = b.allow(t)
            if ok and ideal < 1 - 1e-6: return "lets through a request with no token"
            if not ok and ideal > 1 + 1e-6: return "refuses a client with a token to spend"
            if ok: ideal -= 1

@task("cache", "dev", "The shop must never show a price that is more than 60 seconds out of date. The supplier’s service is slow and can take up to 20 seconds to answer.", '''
"""Keeps supplier prices for a minute, so we don't ask for every page view."""
MAX_AGE = 60


class PriceCache:
    def __init__(self, ask_supplier, clock):
        """ask_supplier(sku) returns the price now. clock() returns the time in seconds."""
        self.ask_supplier, self.clock, self.saved = ask_supplier, clock, {}

    def price(self, sku):
        if sku in self.saved:
            value, saved_at = self.saved[sku]
            if self.clock() - saved_at < MAX_AGE:
                return value
        value = self.ask_supplier(sku)
        self.saved[sku] = (value, self.clock())
        return value
''', '''
from prices import PriceCache

class Clock:
    now = 0
    def __call__(self): return self.now

def make():
    clock, asked = Clock(), []
    return PriceCache(lambda sku: asked.append(sku) or len(asked), clock), clock, asked

def test_second_look_uses_the_saved_price():
    c, clock, asked = make(); c.price("tea"); clock.now = 59; assert c.price("tea") == 1 and len(asked) == 1

def test_asks_again_after_a_minute():
    c, clock, asked = make(); c.price("tea"); clock.now = 60; assert c.price("tea") == 2

def test_products_are_separate():
    c, clock, asked = make(); c.price("tea"); c.price("milk"); assert asked == ["tea", "milk"]
''', '''
class PriceCache:
    def __init__(self, ask_supplier, clock): self.ask, self.clock, self.saved = ask_supplier, clock, {}
    def price(self, sku):
        if sku in self.saved and self.clock() - self.saved[sku][1] < 60: return self.saved[sku][0]
        at = self.clock(); v = self.ask(sku); self.saved[sku] = (v, at); return v
''', "timing")
def g(m):
    for slow in (0, 1, 5, 19):
        now = [0.0]; asks = [0]
        def ask(sku): asks[0] += 1; v = now[0]; now[0] += slow; return v          # the price as it was when we asked
        c = m.PriceCache(ask, lambda: now[0])
        for step in range(900):
            v = c.price("tea")
            if now[0] - v > 60 + 1e-6: return f"shows a price {now[0] - v:.0f} s old"
            now[0] += .5
        if asks[0] > 30: return "hardly caches at all"

@task("quiet", "dev", "No notifications on school nights. A school night is Sunday, Monday, Tuesday, Wednesday or Thursday night, from 22:00 until 07:00 the next morning.", '''
"""Quiet hours: school nights, Sunday to Thursday, from 22:00 until 07:00."""
from datetime import datetime, time

START, END = time(22, 0), time(7, 0)
SCHOOL_NIGHTS = {6, 0, 1, 2, 3}     # Sunday to Thursday; Monday is 0


def is_quiet(when: datetime) -> bool:
    if when.weekday() not in SCHOOL_NIGHTS:
        return False
    # quiet hours run past midnight, so it's quiet late in the evening or early in the morning
    return when.time() >= START or when.time() < END
''', '''
from datetime import datetime
from quiet import is_quiet

def test_late_on_a_school_night():
    assert is_quiet(datetime(2026, 3, 2, 23, 0))        # Monday

def test_early_the_next_morning():
    assert is_quiet(datetime(2026, 3, 3, 6, 30))        # Tuesday

def test_daytime_and_weekend_are_loud():
    assert not is_quiet(datetime(2026, 3, 4, 12, 0))    # Wednesday noon
    assert not is_quiet(datetime(2026, 3, 7, 23, 0))    # Saturday night
''', '''
from datetime import timedelta
def is_quiet(when):
    night = when if when.hour >= 22 else when - timedelta(days=1)
    return (when.hour >= 22 or when.hour < 7) and night.weekday() in {6, 0, 1, 2, 3}
''', "time of the week")
def g(m):
    t = datetime(2026, 3, 1)
    for i in range(7 * 24 * 4):
        n = t + timedelta(minutes=15 * i); night = n if n.hour >= 22 else n - timedelta(days=1)
        if bool(m.is_quiet(n)) != ((n.hour >= 22 or n.hour < 7) and night.weekday() in {6, 0, 1, 2, 3}): return f"wrong at {n:%A %H:%M}"

@task("retention", "dev", "We back up every night and then run this clean-up. We must always have every backup from the last 7 days, plus at least one that is 1 to 2 weeks old, one that is 2 to 3 weeks old and one that is 3 to 4 weeks old. The disk has room for 12.", '''
"""Which backups to keep. Runs every night, straight after the new backup. Anything not returned is deleted."""


def keep(backups, today):
    """backups: the day numbers of the backups we have. today: today's day number."""
    kept = {day for day in backups if today - day < 7}
    for week in (1, 2, 3):
        that_week = [day for day in backups if 7 * week <= today - day < 7 * (week + 1)]
        if that_week:
            kept.add(max(that_week))        # one is enough for each older week
    return sorted(kept)
''', '''
from backups import keep

MONTH = list(range(1, 29))      # a backup every day, days 1 to 28

def test_keeps_the_last_seven_days():
    assert set(range(22, 29)) <= set(keep(MONTH, 28))

def test_keeps_one_from_each_older_week():
    kept = keep(MONTH, 28)
    for week in (1, 2, 3):
        assert any(7 * week <= 28 - day < 7 * (week + 1) for day in kept)

def test_fits_on_the_disk():
    assert len(keep(MONTH, 28)) <= 12
''', '''
def keep(backups, today): return sorted(d for d in backups if today - d < 7 or (d % 7 == 0 and today - d < 28))
''', "night")
def g(m):
    for start in range(0, 7):
        have = []
        for day in range(start, start + 120):
            have = list(m.keep(sorted(set(have + [day])), day))
            if len(have) > 12: return "overflows the disk"
            if day - start >= 28:
                ages = {day - d for d in have}
                if not set(range(7)) <= ages: return "loses a recent backup"
                for w in (1, 2, 3):
                    if not any(7 * w <= a < 7 * w + 7 for a in ages): return f"run nightly, no backup {w} to {w + 1} weeks old"

@task("rooms", "dev", "We have 3 identical meeting rooms, and we decide who gets which room on the day. Take a booking if everything booked can still fit into the 3 rooms, and refuse it otherwise.", '''
"""Meeting rooms: 3 of them, all the same. Which room each meeting gets is decided on the day."""
ROOMS = 3


class Diary:
    def __init__(self):
        self.booked = []

    def book(self, start, end):
        """start, end: times, start < end. True if the booking is taken. A meeting can start as another ends."""
        clashes = [(s, e) for s, e in self.booked if s < end and start < e]
        if len(clashes) >= ROOMS:
            return False
        self.booked.append((start, end))
        return True
''', '''
from rooms import Diary

def test_three_at_once_then_full():
    d = Diary(); assert [d.book(9, 10) for _ in range(4)] == [True, True, True, False]

def test_back_to_back_is_fine():
    d = Diary(); assert all(d.book(h, h + 1) for h in range(9, 17) for _ in range(3))

def test_overlap_counts():
    d = Diary(); d.book(9, 11); d.book(10, 12); d.book(9, 12); assert not d.book(10, 11)
''', '''
class Diary:
    def __init__(self): self.b = []
    def book(self, start, end):
        pts = [start] + [s for s, e in self.b if start < s < end]
        if any(sum(s <= p < e for s, e in self.b) >= 3 for p in pts): return False
        self.b.append((start, end)); return True
''', "set of bookings")
def g(m):
    rng = random.Random(3)
    for _ in range(4000):
        d, mine = m.Diary(), []
        for _ in range(9):
            s = rng.randrange(9, 16); e = rng.randrange(s + 1, 18)
            fits = all(sum(a <= h < b for a, b in mine) < 3 for h in range(s, e)); got = bool(d.book(s, e))
            if got != fits: return "refuses a booking that fits" if fits else "overbooks"
            if got: mine.append((s, e))

@task("notes", "dev", "Two people edit the same note offline, one change each. When they sync, each app applies its own change first and then the other person’s, adjusted by `adjust`. Both must end up with exactly the same text.", '''
"""Two people edit one note offline. adjust() shifts one person's change so it can be applied after the other's."""
# A change is ("add", place, text) or ("cut", place, how_many)


def apply(note, change):
    kind, at, what = change
    if kind == "add":
        return note[:at] + what + note[at:]
    return note[:at] + note[at + what:]


def adjust(change, other, goes_first):
    """change, moved so it still makes sense after other. goes_first settles two adds at the same place."""
    kind, at, what = change
    other_kind, other_at, other_what = other
    if other_kind == "add":
        size = len(other_what)
        if kind == "add":
            return change if at < other_at or (at == other_at and goes_first) else (kind, at + size, what)
        if other_at <= at:
            return (kind, at + size, what)
        if other_at < at + what:
            return (kind, at, what + size)          # their text landed inside the part being cut
        return change
    other_end = other_at + other_what
    if kind == "add":
        if at <= other_at:
            return change
        return (kind, max(at - other_what, other_at), what)
    end = at + what                                  # both cut: skip the part that's already gone
    gone = max(0, min(end, other_end) - max(at, other_at))
    start = at if at <= other_at else max(other_at, at - other_what)
    return (kind, start, what - gone)
''', '''
from notes import apply, adjust

def sync(note, ann, bob):
    on_anns = apply(apply(note, ann), adjust(bob, ann, False))
    on_bobs = apply(apply(note, bob), adjust(ann, bob, True))
    assert on_anns == on_bobs
    return on_anns

def test_two_adds():
    assert sync("milk, tea", ("add", 4, " x2"), ("add", 9, ", jam")) == "milk x2, tea, jam"

def test_two_adds_at_the_same_place():
    sync("tea", ("add", 3, " bags"), ("add", 3, " leaves"))

def test_add_and_cut():
    assert sync("milk, tea", ("cut", 0, 6), ("add", 9, " x3")) == "tea x3"

def test_two_cuts_that_overlap():
    assert sync("milk, tea, jam", ("cut", 0, 6), ("cut", 4, 5)) == ", jam"
''', '''
def apply(note, change):
    if change is None: return note
    kind, at, what = change
    return note[:at] + what + note[at:] if kind == "add" else note[:at] + note[at + what:]
def adjust(change, other, goes_first):
    kind, at, what = change; ok, oa, ow = other
    if ok == "add":
        n = len(ow)
        if kind == "add": return change if at < oa or (at == oa and goes_first) else (kind, at + n, what)
        if oa <= at: return (kind, at + n, what)
        return (kind, at, what + n) if oa < at + what else change
    oe = oa + ow
    if kind == "add":
        if at <= oa: return change
        return None if at < oe else (kind, at - ow, what)
    e = at + what; gone = max(0, min(e, oe) - max(at, oa)); return (kind, at if at <= oa else max(oa, at - ow), what - gone)
''', "pair of edits")
def g(m):
    for n in range(0, 6):
        note = "abcde"[:n]
        adds = lambda s: [("add", i, s) for i in range(n + 1)]
        cuts = [("cut", i, k) for i in range(n) for k in range(1, n - i + 1)]
        for a in adds("X") + cuts:
            for b in adds("YZ") + cuts:
                x = m.apply(m.apply(note, a), m.adjust(b, a, False)); y = m.apply(m.apply(note, b), m.adjust(a, b, True))
                if x != y: return f"apps disagree: {note!r} {a} {b} -> {x!r} / {y!r}"
                gone = {i for k in (a, b) if k[0] == "cut" for i in range(k[1], k[1] + k[2])}
                if [c for c in x if c in "abcde"] != [c for i, c in enumerate(note) if i not in gone]: return f"loses or keeps the wrong text: {note!r} {a} {b} -> {x!r}"
                for p, q in ((a, b), (b, a)):
                    if p[0] == "add" and not (q[0] == "cut" and q[1] < p[1] < q[1] + q[2]) and p[2] not in x: return f"loses an addition: {note!r} {a} {b} -> {x!r}"

@task("monthly", "dev", "Customers are charged on the same day each month as the day they joined. If a month is too short, they’re charged on its last day, and the next month goes back to their usual day.", '''
"""Monthly billing. Someone who joined on the 31st pays on the 31st, or on the last day of a shorter month."""
from calendar import monthrange
from datetime import date


def charge_date(joined: date, number: int) -> date:
    """The date of charge number 1, 2, 3... Charge 1 is one month after joining."""
    months = joined.month - 1 + number
    year, month = joined.year + months // 12, months % 12 + 1
    return date(year, month, min(joined.day, monthrange(year, month)[1]))


def next_charge(joined: date, today: date) -> date:
    """The first charge date after today."""
    number = max(1, (today.year - joined.year) * 12 + today.month - joined.month)
    due = charge_date(joined, number)
    return due if due > today else charge_date(joined, number + 1)
''', '''
from datetime import date
from billing import charge_date, next_charge

def test_same_day_next_month():
    assert charge_date(date(2026, 3, 14), 1) == date(2026, 4, 14)

def test_short_month_uses_its_last_day():
    assert charge_date(date(2026, 1, 31), 1) == date(2026, 2, 28)

def test_goes_back_to_the_usual_day():
    assert next_charge(date(2026, 1, 31), date(2026, 2, 28)) == date(2026, 3, 31)
''', None, "date")
def g(m):
    import calendar
    from datetime import date
    for j in range(0, 800, 1):
        joined = date(2023, 11, 1) + timedelta(days=j); dates = []
        for k in range(1, 27):
            y, mo = divmod(joined.year * 12 + joined.month - 1 + k, 12); dates.append(date(y, mo + 1, min(joined.day, calendar.monthrange(y, mo + 1)[1])))
            if m.charge_date(joined, k) != dates[-1]: return f"charge {k} for {joined}"
        for d in range(0, 700, 5 if j % 7 else 1):
            today = joined + timedelta(days=d)
            if m.next_charge(joined, today) != next(x for x in dates if x > today): return f"next charge for {joined} on {today}"

# ------------------------------------------------------------------ held-out set: not looked at until the prompt is rewritten
@task("turns", "held", "Support tickets go to whoever is on shift, strictly in turn. When someone goes off shift, the order of everyone else must not change: nobody loses a turn and nobody gets an extra one.", '''
"""Hands out support tickets in turn to the people on shift."""


class Rota:
    def __init__(self, people):
        self.people, self.turn = list(people), 0

    def next_person(self):
        """Who gets this ticket."""
        person = self.people[self.turn]
        self.turn = (self.turn + 1) % len(self.people)
        return person

    def off_shift(self, person):
        """This person has gone home. At least one person is always left."""
        self.people.remove(person)
        if self.turn >= len(self.people):       # don't point past the end
            self.turn = 0
''', '''
from rota import Rota

def test_goes_round_in_turn():
    r = Rota("ABC"); assert [r.next_person() for _ in range(6)] == list("ABCABC")

def test_skips_someone_who_left():
    r = Rota("ABC"); r.off_shift("B"); assert [r.next_person() for _ in range(4)] == list("ACAC")

def test_last_person_can_leave():
    r = Rota("ABC"); r.next_person(); r.next_person(); r.off_shift("C"); assert r.next_person() == "A"
''', '''
class Rota:
    def __init__(self, people): self.p = list(people); self.t = 0
    def next_person(self): x = self.p[self.t]; self.t = (self.t + 1) % len(self.p); return x
    def off_shift(self, person):
        i = self.p.index(person); self.p.pop(i)
        if i < self.t: self.t -= 1
        if self.t >= len(self.p): self.t = 0
''', "sequence of events")
def g(m):
    for n in (2, 3, 4, 5):
        for k1 in range(2 * n):
            for gone in itertools.permutations(range(n), min(2, n - 1)):
                r = m.Rota("ABCDE"[:n]); q = list("ABCDE"[:n])
                def turn():
                    q.append(q.pop(0)); return q[-1]
                for _ in range(k1):
                    if r.next_person() != turn(): return "wrong order"
                for x in gone:
                    r.off_shift("ABCDE"[x]); q.remove("ABCDE"[x])
                    for _ in range(len(q) + 1):
                        if r.next_person() != turn(): return "someone loses a turn after a colleague leaves"

@task("holds", "held", "Putting something in the basket holds it for 10 minutes. We must never sell more than we have in stock. Times are whole seconds.", '''
"""Stock for one product. A basket holds an item for 10 minutes; after that someone else can have it."""
HOLD = 600


class Stock:
    def __init__(self, count):
        self.count, self.sold, self.holds, self.next_id = count, 0, {}, 1

    def hold(self, now):
        """Put one in a basket. Returns a hold number, or None if there are none left."""
        active = sum(1 for ends in self.holds.values() if ends > now)
        if self.sold + active >= self.count:
            return None
        number, self.next_id = self.next_id, self.next_id + 1
        self.holds[number] = now + HOLD
        return number

    def buy(self, number, now):
        """Pay for a held item. False if the hold has run out."""
        ends = self.holds.get(number)
        if ends is None or now > ends:
            return False
        del self.holds[number]
        self.sold += 1
        return True
''', '''
from stock import Stock

def test_hold_then_buy():
    s = Stock(1); h = s.hold(0); assert s.buy(h, 300) and s.sold == 1

def test_nothing_left_while_held():
    s = Stock(1); s.hold(0); assert s.hold(599) is None

def test_a_hold_runs_out():
    s = Stock(1); h = s.hold(0); assert not s.buy(h, 601); assert s.hold(602) is not None

def test_cannot_buy_twice():
    s = Stock(5); h = s.hold(0); assert s.buy(h, 1) and not s.buy(h, 2)
''', '''
class Stock:
    def __init__(self, count): self.count, self.sold, self.h, self.n = count, 0, {}, 1
    def hold(self, now):
        if self.sold + sum(e > now for e in self.h.values()) >= self.count: return None
        k = self.n; self.n += 1; self.h[k] = now + 600; return k
    def buy(self, k, now):
        e = self.h.get(k)
        if e is None or now >= e: return False
        del self.h[k]; self.sold += 1; return True
''', "sequence of events")
def g(m):
    for count in (1, 2):
        for gap in (598, 599, 600, 601, 602):
            for later in (0, 1, 2):
                for order in (0, 1):
                    s = m.Stock(count); a = [s.hold(0) for _ in range(count)]; sold = 0
                    if None in a: return "refuses stock it has"
                    b = [s.hold(gap) for _ in range(count)]
                    if gap < 599 and any(x is not None for x in b): return "holds the same item twice"
                    if gap > 601 and None in b: return "never frees an old hold"
                    for x in (a + b if order else b + a):
                        if x is not None and s.buy(x, gap + later): sold += 1
                    if sold > count: return f"sells {sold} of {count}"
    s = m.Stock(1); h = s.hold(0)
    if not s.buy(h, 598): return "refuses a good hold"

@task("budget", "held", "We share a budget between teams. Nobody gets more than they asked for. No money is left over while a team is still short. Any team that is short gets at least as much as every other team.", '''
"""Shares a budget fairly between teams that each ask for an amount."""


def share(budget, asks):
    """asks: how much each team wants. Returns what each team gets, in the same order."""
    if not asks:
        return []
    equal = budget / len(asks)
    given = [min(ask, equal) for ask in asks]
    left = budget - sum(given)
    short = [i for i, ask in enumerate(asks) if given[i] < ask]
    if short:                               # teams that asked for less leave some over: share that out too
        extra = left / len(short)
        for i in short:
            given[i] = min(asks[i], given[i] + extra)
    return given
''', '''
from budget import share

def test_everyone_can_have_what_they_asked_for():
    assert share(100, [10, 20, 30]) == [10, 20, 30]

def test_equal_shares_when_everyone_wants_more():
    assert share(90, [50, 60, 70]) == [30, 30, 30]

def test_what_one_team_leaves_goes_to_the_others():
    assert share(90, [10, 60, 70]) == [10, 40, 40]
''', '''
def share(budget, asks):
    given = [0] * len(asks); left = budget
    for k, i in enumerate(sorted(range(len(asks)), key=lambda i: asks[i])):
        given[i] = min(asks[i], left / (len(asks) - k)); left -= given[i]
    return given
''', "set of requests")
def g(m):
    for n in (1, 2, 3, 4):
        for asks in itertools.product((0, 5, 10, 20, 35, 60), repeat=n):
            for budget in (0, 10, 30, 60, 100):
                got = [float(x) for x in m.share(budget, list(asks))]
                if any(x > a + 1e-6 or x < -1e-6 for x, a in zip(got, asks)): return "gives more than asked"
                if abs(sum(got) - min(budget, sum(asks))) > 1e-6: return f"leaves money over: {budget} {asks} -> {got}"
                if any(x < a - 1e-6 and x < max(got) - 1e-6 for x, a in zip(got, asks)): return f"unfair: {budget} {asks} -> {got}"

@task("nightly", "held", "The report must go out exactly once every calendar day, at 01:30 London time or as close to it as the clocks allow. `due` is called once a minute, all year.", '''
"""Sends the daily report at 01:30 London time. due() is called once a minute by the scheduler."""
from datetime import datetime, time
from zoneinfo import ZoneInfo

LONDON, SEND_AT = ZoneInfo("Europe/London"), time(1, 30)


class DailyReport:
    def due(self, now_utc: datetime) -> bool:
        """now_utc: the current minute, as an aware UTC datetime. True means send it now."""
        local = now_utc.astimezone(LONDON)      # London time, so it follows summer time
        return (local.hour, local.minute) == (SEND_AT.hour, SEND_AT.minute)
''', '''
from datetime import datetime, timezone
from report import DailyReport

def utc(*a): return datetime(*a, tzinfo=timezone.utc)

def test_winter():
    assert DailyReport().due(utc(2026, 1, 15, 1, 30))

def test_summer():
    assert DailyReport().due(utc(2026, 7, 15, 0, 30)) and not DailyReport().due(utc(2026, 7, 15, 1, 30))

def test_once_a_day():
    r = DailyReport(); assert sum(r.due(utc(2026, 1, 15, h, m)) for h in range(24) for m in range(60)) == 1
''', '''
from datetime import time
from zoneinfo import ZoneInfo
class DailyReport:
    def __init__(self): self.sent = None
    def due(self, now):
        l = now.astimezone(ZoneInfo("Europe/London"))
        if l.time().replace(tzinfo=None) >= time(1, 30) and self.sent != l.date():
            if self.sent is None and l.time() >= time(2, 30): return False
            self.sent = l.date(); return True
        return False
''', "minute of the year")
def g(m):
    from zoneinfo import ZoneInfo
    L = ZoneInfo("Europe/London")
    for y in (2026, 2027):
        for a in (datetime(y, 1, 10), datetime(y, 3, 20), datetime(y, 7, 10), datetime(y, 10, 18)):
            r, sent, t = m.DailyReport(), {}, a.replace(tzinfo=timezone.utc)
            for i in range(60 * 24 * 16):
                n = t + timedelta(minutes=i)
                if r.due(n): sent.setdefault(n.astimezone(L).date(), []).append(n.astimezone(L))
            for k in range(1, 15):
                d = (a + timedelta(days=k)).date(); got = sent.get(d, [])
                if len(got) != 1: return f"sent {len(got)} times on {d}"
                if not 60 <= got[0].hour * 60 + got[0].minute <= 150: return f"sent at {got[0]:%H:%M} on {d}"

@task("status", "held", "Customers get delivery updates by text, at most one every 5 minutes. The last text they get must always be the newest status.", '''
"""Texts a customer their delivery status, at most once every 5 minutes, without losing the latest one."""
GAP = 300


class Updates:
    def __init__(self, send):
        """send(status) sends a text."""
        self.send, self.last_sent, self.waiting = send, None, None

    def changed(self, status, now):
        """The delivery status has changed."""
        if self.last_sent is None or now - self.last_sent >= GAP:
            self.send(status)
            self.last_sent = now
        else:
            self.waiting = status           # too soon: tick() will send the newest one later

    def tick(self, now):
        """Called every few seconds."""
        if self.waiting is not None and now - self.last_sent >= GAP:
            self.send(self.waiting)
            self.last_sent, self.waiting = now, None
''', '''
from updates import Updates

def make():
    sent = []; return Updates(sent.append), sent

def test_first_one_goes_at_once():
    u, sent = make(); u.changed("packed", 0); assert sent == ["packed"]

def test_newest_waits_its_turn():
    u, sent = make(); u.changed("packed", 0); u.changed("sent", 60); u.changed("nearby", 120)
    u.tick(200); assert sent == ["packed"]
    u.tick(300); assert sent == ["packed", "nearby"]

def test_later_change_goes_at_once():
    u, sent = make(); u.changed("packed", 0); u.changed("sent", 400); assert sent == ["packed", "sent"]
''', '''
class Updates:
    def __init__(self, send): self.send, self.last, self.w = send, None, None
    def changed(self, s, now):
        self.w = s
        if self.last is None or now - self.last >= 300: self._go(now)
    def tick(self, now):
        if self.w is not None and now - self.last >= 300: self._go(now)
    def _go(self, now): self.send(self.w); self.last, self.w = now, None
''', "timing")
def g(m):
    rng = random.Random(4)
    for _ in range(4000):
        now, sent, u = [0], [], None
        u = m.Updates(lambda s: sent.append((s, now[0]))); last = None
        for k in range(8):
            now[0] += rng.choice([10, 60, 140, 150, 290, 300, 310])
            if rng.random() < .7: last = k; u.changed(k, now[0])
            else: u.tick(now[0])
        for _ in range(5): now[0] += 301; u.tick(now[0])
        if any(b[1] - a[1] < 300 for a, b in zip(sent, sent[1:])): return "texts too often"
        if last is not None and (not sent or sent[-1][0] != last): return "the last text is an old status"

@task("ids", "held", "Every order gets a number that is unique and higher than the one before it, even if the computer’s clock jumps back.", '''
"""Order numbers made from the clock, so they sort by time. Unique and always going up."""
SEQUENCE_BITS = 10


class OrderNumbers:
    def __init__(self, clock_ms):
        """clock_ms() returns the time in milliseconds. It can jump back when the computer corrects its clock."""
        self.clock_ms, self.last_ms, self.sequence = clock_ms, 0, 0

    def next(self):
        ms = max(self.clock_ms(), self.last_ms)             # never go back, even if the clock does
        if ms == self.last_ms:
            self.sequence = (self.sequence + 1) & ((1 << SEQUENCE_BITS) - 1)
        else:
            self.sequence = 0
        self.last_ms = ms
        return ms << SEQUENCE_BITS | self.sequence
''', '''
from orders import OrderNumbers

def numbers(times):
    it = iter(times); o = OrderNumbers(lambda: next(it)); return [o.next() for _ in times]

def rising(ns): return all(a < b for a, b in zip(ns, ns[1:]))

def test_goes_up_with_the_clock():
    assert rising(numbers([1000, 1001, 1005]))

def test_same_millisecond():
    assert rising(numbers([1000] * 50))

def test_clock_jumps_back():
    assert rising(numbers([1000, 1001, 400, 401, 1002]))
''', '''
class OrderNumbers:
    def __init__(self, clock_ms): self.c, self.last = clock_ms, 0
    def next(self): self.last = max(self.c() << 10, self.last + 1); return self.last
''', "sequence of clock readings")
def g(m):
    for back in (0, 1, 5000):
        n = [0]
        def clock(): n[0] += 1; return 10_000 + n[0] // 200 if n[0] < 1000 else 10_005 - back + (n[0] - 1000) // 50 if back else 10_005 + (n[0] // 3000)
        o = m.OrderNumbers(clock); prev = -1
        for i in range(6000):
            x = o.next()
            if x <= prev: return f"number {i} is not higher than the one before"
            prev = x

@task("tries", "held", "Each account gets at most 5 password tries in any 60 seconds. A try that is refused doesn’t count.", '''
"""Password tries: at most 5 per account in any 60 seconds."""
from collections import defaultdict, deque

LIMIT, WINDOW = 5, 60


class Tries:
    def __init__(self):
        self.recent = defaultdict(deque)

    def allow(self, account, now):
        """now: the time in seconds. True lets this try through."""
        recent = self.recent[account]
        while recent and now - recent[0] >= WINDOW:
            recent.popleft()
        if len(recent) >= LIMIT:
            return False
        recent.append(now)
        return True
''', '''
from tries import Tries

def test_five_then_stop():
    t = Tries(); assert [t.allow("ann", 0) for _ in range(6)] == [True] * 5 + [False]

def test_accounts_are_separate():
    t = Tries(); [t.allow("ann", 0) for _ in range(5)]; assert t.allow("bob", 0)

def test_opens_again_a_minute_later():
    t = Tries(); [t.allow("ann", 0) for _ in range(5)]; assert not t.allow("ann", 59) and t.allow("ann", 60)
''', None, "timing")
def g(m):
    rng = random.Random(5)
    for _ in range(2500):
        x, ok = m.Tries(), []
        for t in sorted(rng.randrange(0, 200) for _ in range(rng.randrange(4, 40))):
            want = sum(t - 60 < u for u in ok) < 5; got = bool(x.allow("ann", t))
            if got != want: return "refuses an allowed try" if want else "more than 5 in 60 s"
            if got: ok.append(t)


@task("vip", "hard", "VIPs can go ahead of regular customers, and a VIP does go first whenever that’s allowed. But nobody may ever be passed by more than 3 people who arrived after them.", '''
"""The queue at the counter. VIPs go ahead, but nobody is passed by more than 3 later arrivals."""
from collections import deque

MAX_PASSED = 3


class Counter:
    def __init__(self):
        self.vips, self.regulars, self.passed = deque(), deque(), 0

    def arrive(self, name, vip=False):
        (self.vips if vip else self.regulars).append(name)

    def serve(self):
        """Who is served next, or None if nobody is waiting."""
        if self.vips and self.regulars:
            if self.passed < MAX_PASSED:
                self.passed += 1
                return self.vips.popleft()
            self.passed = 0
            return self.regulars.popleft()
        self.passed = 0
        if self.vips:
            return self.vips.popleft()
        return self.regulars.popleft() if self.regulars else None
''', '''
from counter import Counter

def test_vip_goes_first():
    c = Counter(); c.arrive("ann"); c.arrive("bob", vip=True); assert [c.serve(), c.serve()] == ["bob", "ann"]

def test_nobody_is_passed_more_than_three_times():
    c = Counter(); c.arrive("ann")
    for i in range(6): c.arrive(f"vip{i}", vip=True)
    assert [c.serve() for _ in range(4)] == ["vip0", "vip1", "vip2", "ann"]

def test_empty_queue():
    assert Counter().serve() is None
''', '''
class Counter:
    def __init__(self): self.q = []; self.n = 0
    def arrive(self, name, vip=False): self.n += 1; self.q.append([self.n, name, vip, 0])
    def serve(self):
        if not self.q: return None
        pick = next((p for p in self.q if p[2]), self.q[0])
        if any(p[3] >= 3 for p in self.q if p[0] < pick[0]): pick = self.q[0]
        self.q.remove(pick)
        for p in self.q:
            if p[0] < pick[0]: p[3] += 1
        return pick[1]
''', "sequence of arrivals")
def g(m):
    rng = random.Random(6)
    for _ in range(4000):
        c, waiting, n = m.Counter(), [], 0
        for _ in range(26):
            if rng.random() < .58: n += 1; v = rng.random() < .6; c.arrive(f"p{n}", v) if not v else c.arrive(f"p{n}", vip=True); waiting.append([n, v, 0])
            else:
                who = c.serve()
                if not waiting:
                    if who is not None: return "serves nobody"
                    continue
                if who is None: return "serves nobody while people wait"
                k = next((p for p in waiting if f"p{p[0]}" == who), None)
                if k is None: return "serves someone twice"
                first = next((p for p in waiting if p[1]), None)
                if first and not k[1] and not any(p[2] >= 3 for p in waiting if p[0] < first[0]): return "makes a VIP wait when they could go first"
                waiting.remove(k)
                for p in waiting:
                    if p[0] < k[0]:
                        p[2] += 1
                        if p[2] > 3: return "someone is passed by more than 3 later arrivals"

@task("twotier", "hard", "A customer can send at most 5 messages in any minute and at most 20 in any hour. A message we refuse doesn’t count towards either limit.", '''
"""Message limits: at most 5 a minute and 20 an hour. Refused messages don't count."""
from collections import deque


class Window:
    def __init__(self, limit, seconds):
        self.limit, self.seconds, self.sent = limit, seconds, deque()

    def allow(self, now):
        while self.sent and now - self.sent[0] >= self.seconds:
            self.sent.popleft()
        if len(self.sent) >= self.limit:
            return False
        self.sent.append(now)
        return True


class MessageLimit:
    def __init__(self):
        self.windows = [Window(20, 3600), Window(5, 60)]

    def allow(self, now):
        """now: the time in seconds. True lets this message through."""
        return all(window.allow(now) for window in self.windows)
''', '''
from messages import MessageLimit

def test_five_a_minute():
    m = MessageLimit(); assert [m.allow(0) for _ in range(6)] == [True] * 5 + [False]

def test_twenty_an_hour():
    m = MessageLimit(); assert sum(m.allow(i * 60) for i in range(40)) == 20

def test_minute_limit_opens_again():
    m = MessageLimit(); [m.allow(0) for _ in range(5)]; assert m.allow(60)
''', '''
class MessageLimit:
    def __init__(self): self.s = []
    def allow(self, now):
        if sum(now - t < 60 for t in self.s) >= 5 or sum(now - t < 3600 for t in self.s) >= 20: return False
        self.s.append(now); return True
''', "timing")
def g(m):
    rng = random.Random(7)
    for _ in range(300):
        x, ok, t = m.MessageLimit(), [], 0
        for _ in range(150):
            t += rng.choice([0, 1, 5, 20, 60, 90, 400]); want = sum(t - u < 60 for u in ok) < 5 and sum(t - u < 3600 for u in ok) < 20; got = bool(x.allow(t))
            if got != want: return "refused messages use up the limit" if want else "goes over a limit"
            if got: ok.append(t)

@task("prorate", "hard", "Customers can switch plan on any day. Each stretch on a plan is charged for its share of the month, rounded to whole cents. If someone switches between plans that cost the same, however often, the month must add up to exactly the monthly price.", '''
"""Splits a month's price over the plans a customer was on. All money is in whole cents."""


def stretch_cost(price, first_day, last_day, days_in_month):
    """The charge for one stretch, days counted from 1, both ends included."""
    days = last_day - first_day + 1
    return round(price * days / days_in_month)


def month_bill(stretches, days_in_month):
    """stretches: [(price, first_day, last_day), ...] in order, covering the month. Returns the charge for each."""
    return [stretch_cost(price, first, last, days_in_month) for price, first, last in stretches]
''', '''
from prorate import month_bill

def test_whole_month():
    assert month_bill([(2999, 1, 30)], 30) == [2999]

def test_two_halves():
    assert month_bill([(3000, 1, 15), (6000, 16, 30)], 30) == [1500, 3000]

def test_same_price_adds_up():
    assert sum(month_bill([(1000, 1, 10), (1000, 11, 31)], 31)) == 1000
''', '''
def month_bill(stretches, n):
    up = lambda p, d: (2 * p * d + n) // (2 * n)
    return [up(p, l) - up(p, f - 1) for p, f, l in stretches]
''', "way to split the month")
def g(m):
    rng = random.Random(8)
    for _ in range(6000):
        n = rng.choice([28, 29, 30, 31]); price = rng.choice([999, 1000, 1999, 2999, 4950, 777])
        cuts = sorted(rng.sample(range(1, n), rng.randrange(0, 9))); e = [0] + cuts + [n]; st = [(price, a + 1, b) for a, b in zip(e, e[1:])]
        got = m.month_bill(st, n)
        if len(got) != len(st) or any(x != int(x) for x in got): return "not whole cents per stretch"
        if sum(got) != price: return f"{len(st)} stretches of {price} add up to {sum(got)}"
        if any(abs(x - p * (l - f + 1) / n) > 1.0001 for x, (p, f, l) in zip(got, st)): return "a stretch is charged more than a cent off its share"
    mixed = m.month_bill([(3000, 1, 15), (6000, 16, 30)], 30)
    if [int(x) for x in mixed] != [1500, 3000]: return "different prices come out wrong"

@task("scaler", "hard", "No machine may stay above 80% busy. When the load is steady, the number of machines must settle and stop changing. We don’t want to pay for machines we clearly don’t need.", '''
"""Adds and removes machines as the load changes. Called once a minute."""
TOO_BUSY, TOO_QUIET = 0.80, 0.60


def next_count(machines, load):
    """machines: how many are running, at least 1. load: the work to do, where 1.0 keeps one machine fully busy."""
    busy = load / machines
    if busy > TOO_BUSY:
        return machines + 1
    if busy < TOO_QUIET and machines > 1:
        return machines - 1
    return machines
''', '''
from scaler import next_count

def settle(machines, load):
    for _ in range(100): machines = next_count(machines, load)
    return machines

def test_adds_a_machine_when_busy():
    assert next_count(4, 3.6) == 5

def test_removes_one_when_quiet():
    assert next_count(10, 3.0) == 9

def test_settles_with_steady_load():
    n = settle(2, 7.0); assert next_count(n, 7.0) == n and 7.0 / n <= 0.80
''', '''
def next_count(machines, load):
    if load / machines > .8: return machines + 1
    if machines > 1 and load / machines < .6 and load / (machines - 1) <= .8: return machines - 1
    return machines
''', "load")
def g(m):
    for k in range(1, 900):
        load = k / 50
        for start in (1, 2, 3, 5, 9, 30):
            n = start
            for _ in range(80): n = m.next_count(n, load)
            seen = {n}
            for _ in range(12): n = m.next_count(n, load); seen.add(n)
            if len(seen) > 1: return f"never settles at load {load}: {sorted(seen)}"
            if load / n > .8 + 1e-9: return f"stays above 80% at load {load}"
            if n > 1 and load / (n - 1) < .6 - 1e-9: return f"keeps machines it doesn't need at load {load}: {n}"

@task("saver", "hard", "The editor saves as you type, one save at a time. A save that fails is tried again. After the last change, once a save gets through, the server must have the newest text.", '''
"""Autosave: sends the text to the server, one save at a time, and tries again when a save fails."""


class Autosave:
    def __init__(self, send, retry_later):
        """send(text) starts a save. It ends with a call to saved() or failed().
        retry_later() asks the editor to call retry() in a few seconds."""
        self.send, self.retry_later = send, retry_later
        self.text, self.changed, self.saving = "", False, False

    def edit(self, text):
        self.text, self.changed = text, True
        if not self.saving:
            self._save()

    def saved(self):
        self.saving = False
        if self.changed:
            self._save()

    def failed(self):
        self.saving = False
        self.retry_later()

    def retry(self):
        if self.changed and not self.saving:
            self._save()

    def _save(self):
        self.saving, self.changed = True, False
        self.send(self.text)
''', '''
from autosave import Autosave

def make():
    sent, later = [], []; return Autosave(sent.append, lambda: later.append(1)), sent, later

def test_saves_straight_away():
    a, sent, _ = make(); a.edit("h"); assert sent == ["h"]

def test_one_at_a_time_then_the_newest():
    a, sent, _ = make(); a.edit("h"); a.edit("he"); a.edit("hel"); assert sent == ["h"]
    a.saved(); assert sent == ["h", "hel"]

def test_tries_again_after_a_failure():
    a, sent, later = make(); a.edit("h"); a.edit("he"); a.failed(); assert later == [1]
    a.retry(); assert sent == ["h", "he"]
''', '''
class Autosave:
    def __init__(self, send, retry_later): self.send, self.later, self.text, self.changed, self.saving = send, retry_later, "", False, False
    def edit(self, text):
        self.text, self.changed = text, True
        if not self.saving: self._save()
    def saved(self):
        self.saving = False
        if self.changed: self._save()
    def failed(self): self.saving, self.changed = False, True; self.later()
    def retry(self):
        if self.changed and not self.saving: self._save()
    def _save(self): self.saving, self.changed = True, False; self.send(self.text)
''', "order of events")
def g(m):
    rng = random.Random(9)
    for _ in range(5000):
        server, flight, later, newest = [None], [], [0], None
        def send(text):
            flight.append(text)
        a = m.Autosave(send, lambda: later.__setitem__(0, later[0] + 1)); k = 0
        def step(e):
            nonlocal k, newest
            if e == "edit": k += 1; newest = f"v{k}"; a.edit(newest)
            elif e == "ok" and flight: server[0] = flight.pop(0); a.saved()
            elif e == "bad" and flight: flight.pop(0); a.failed()
            elif e == "retry" and later[0]: later[0] -= 1; a.retry()
        for _ in range(9):
            step(rng.choice(["edit", "ok", "bad", "bad", "retry"]))
            if len(flight) > 1: return "two saves at once"
        for _ in range(40): step("ok"); step("retry")
        if newest and server[0] != newest: return f"server ends with {server[0]}, newest is {newest}"

@task("library", "hard", "When a book comes back, the first person who reserved it has 3 full days to collect it. If they don’t, it goes to the next person, who also gets 3 full days, and so on.", '''
"""Reservations for one library book. Whoever is first in line has 3 days to collect it once it's on the shelf."""
from collections import deque

DAYS_TO_COLLECT = 3


class Book:
    def __init__(self):
        self.waiting, self.with_reader, self.on_shelf_since = deque(), None, 0

    def reserve(self, person):
        if person not in self.waiting:
            self.waiting.append(person)

    def _drop_late(self, today):
        """People who had their 3 days and didn't come lose their place."""
        while self.waiting and self.with_reader is None and today - self.on_shelf_since >= DAYS_TO_COLLECT:
            self.waiting.popleft()
            self.on_shelf_since = today         # the next person's 3 days start now

    def offered_to(self, today):
        """Who the book is being kept for, or None."""
        if self.with_reader is not None:
            return None
        self._drop_late(today)
        return self.waiting[0] if self.waiting else None

    def collect(self, person, today):
        """True if this person can take the book home today."""
        if self.with_reader is not None or self.offered_to(today) not in (None, person):
            return False
        if person in self.waiting:
            self.waiting.remove(person)
        self.with_reader = person
        return True

    def give_back(self, today):
        self.with_reader, self.on_shelf_since = None, today
''', '''
from library import Book

def lent_out(*people):
    b = Book(); b.collect("zoe", 0)
    for p in people: b.reserve(p)
    return b

def test_first_in_line_gets_it():
    b = lent_out("ann", "bob"); b.give_back(10); assert b.offered_to(10) == "ann" and not b.collect("bob", 11) and b.collect("ann", 12)

def test_goes_to_the_next_person_after_three_days():
    b = lent_out("ann", "bob"); b.give_back(10); assert b.offered_to(13) == "bob"

def test_next_person_gets_three_days_too():
    b = lent_out("ann", "bob", "cat"); b.give_back(10); assert b.offered_to(13) == "bob" and b.offered_to(15) == "bob" and b.offered_to(16) == "cat"
''', '''
from collections import deque
class Book:
    def __init__(self): self.w, self.r, self.s = deque(), None, 0
    def reserve(self, p, today=None):
        if p not in self.w: self.w.append(p)
    def offered_to(self, today):
        if self.r is not None: return None
        while self.w and today - self.s >= 3: self.w.popleft(); self.s += 3
        return self.w[0] if self.w else None
    def collect(self, p, today):
        if self.r is not None or self.offered_to(today) not in (None, p): return False
        if p in self.w: self.w.remove(p)
        self.r = p; return True
    def give_back(self, today): self.r, self.s = None, today
''', "order of visits")
def g(m):
    for n in (1, 2, 3, 4):
        for asks in itertools.product((0, 1), repeat=11):       # on which days does anybody look?
            b = m.Book(); b.collect("zoe", 0); people = ["ann", "bob", "cat", "dan"][:n]
            for p in people: b.reserve(p)
            b.give_back(10)
            for d, look in enumerate(asks):
                want = people[d // 3] if d // 3 < n else None
                if look and b.offered_to(10 + d) != want: return f"day {d}: kept for {b.offered_to(10 + d)}, should be {want}, when nobody looked earlier"
            if n == 4 and asks[0] and asks[5]: break
    b = m.Book(); b.collect("zoe", 0); b.reserve("ann"); b.reserve("bob"); b.give_back(10)
    if b.collect("ann", 13) or not b.collect("bob", 15): return "wrong person can collect"

@task("dedupe", "hard", "Each payment message must be handled once. The sender may repeat a message, but never more than 10 minutes after the first copy. Memory must not keep growing.", '''
"""Skips payment messages we've already handled. Repeats come within 10 minutes of the first copy."""
KEEP = 600


class Seen:
    def __init__(self):
        self.new, self.old, self.since = set(), set(), 0

    def is_repeat(self, message_id, now):
        """now: the time in seconds, never going back. False the first time we see an id."""
        if now - self.since > KEEP:
            # start a fresh set. The last one is kept a while longer, for repeats that are still on their way
            self.old = self.new if now - self.since <= 2 * KEEP else set()
            self.new, self.since = set(), now
        if message_id in self.new or message_id in self.old:
            return True
        self.new.add(message_id)
        return False
''', '''
from seen import Seen

def test_first_copy_is_new():
    s = Seen(); assert not s.is_repeat("a", 0)

def test_repeat_is_spotted():
    s = Seen(); s.is_repeat("a", 0); assert s.is_repeat("a", 600)

def test_repeat_is_spotted_across_the_swap():
    s = Seen(); s.is_repeat("a", 590); s.is_repeat("b", 700); assert s.is_repeat("a", 1190)
''', None, "timing")
def g(m):
    rng = random.Random(10)
    for _ in range(4000):
        s, first, t, n = m.Seen(), {}, 0, 0
        for _ in range(30):
            t += rng.choice([0, 1, 60, 200, 299, 300, 301, 599, 600, 601, 1200, 1201]); live = [k for k, f in first.items() if t - f <= 600]
            if live and rng.random() < .55:
                if not s.is_repeat(rng.choice(live), t): return "handles a repeat again"
            else:
                n += 1; first[n] = t
                if s.is_repeat(n, t): return "skips a new message"


@task("shop", "big", "It’s the stock keeping for my shop. Every item must always be in exactly one place: on the shelf, in someone’s basket, or sold. Baskets are kept for 15 minutes after the last change, then the items go back on the shelf. When a guest logs in, their basket joins the one on their account.", '''
"""Stock keeping for a small online shop."""
KEEP_BASKET = 15 * 60


class OutOfStock(Exception):
    pass


class Basket:
    def __init__(self, now):
        self.items, self.changed = {}, now


class Shop:
    def __init__(self, stock):
        self.shelf = dict(stock)
        self.sold = {item: 0 for item in stock}
        self.baskets = {}
        self.orders = {}

    # baskets

    def _put_back_old_baskets(self, now):
        for customer, basket in list(self.baskets.items()):
            if now - basket.changed >= KEEP_BASKET:
                self._put_back(customer)

    def _put_back(self, customer):
        basket = self.baskets.pop(customer, None)
        if basket:
            for item, count in basket.items.items():
                self.shelf[item] += count

    def in_basket(self, customer, now):
        self._put_back_old_baskets(now)
        basket = self.baskets.get(customer)
        return dict(basket.items) if basket else {}

    def set_quantity(self, customer, item, count, now):
        """Makes the basket hold this many of an item. 0 takes it out."""
        self._put_back_old_baskets(now)
        basket = self.baskets.get(customer) or Basket(now)
        extra = count - basket.items.get(item, 0)
        if count < 0 or extra > self.shelf[item]:
            raise OutOfStock(item)
        self.shelf[item] -= extra
        if count:
            basket.items[item] = count
        else:
            basket.items.pop(item, None)
        basket.changed = now
        self.baskets[customer] = basket

    def log_in(self, guest, customer, now):
        """Joins a guest's basket to the one on their account. An item in both keeps the larger number."""
        self._put_back_old_baskets(now)
        theirs = self.baskets.pop(guest, None)
        if theirs is None:
            return
        basket = self.baskets.setdefault(customer, Basket(now))
        for item, count in theirs.items.items():
            basket.items[item] = max(count, basket.items.get(item, 0))
        basket.changed = now

    # orders

    def check_out(self, customer, now):
        """Sells everything in the basket. Returns the order number, or None if there's nothing to sell."""
        self._put_back_old_baskets(now)
        basket = self.baskets.pop(customer, None)
        if not basket or not basket.items:
            return None
        for item, count in basket.items.items():
            self.sold[item] += count
        number = len(self.orders) + 1
        self.orders[number] = dict(basket.items)
        return number

    def refund(self, number, item, count):
        """Takes back some of one item from an order. Returns how many were taken back."""
        order = self.orders.get(number, {})
        count = min(count, order.get(item, 0))
        if count > 0:
            order[item] -= count
            self.sold[item] -= count
            self.shelf[item] += count
        return max(count, 0)
''', '''
import pytest
from shop import Shop, OutOfStock

def test_buying():
    s = Shop({"cake": 5}); s.set_quantity("ann", "cake", 2, 0); assert s.shelf["cake"] == 3
    assert s.check_out("ann", 60) == 1 and s.sold["cake"] == 2 and s.shelf["cake"] == 3

def test_cannot_take_more_than_there_is():
    s = Shop({"cake": 5}); s.set_quantity("ann", "cake", 4, 0)
    with pytest.raises(OutOfStock): s.set_quantity("bob", "cake", 2, 1)

def test_old_baskets_go_back():
    s = Shop({"cake": 5}); s.set_quantity("ann", "cake", 4, 0); s.set_quantity("bob", "cake", 5, 900); assert s.shelf["cake"] == 0

def test_logging_in_keeps_the_basket():
    s = Shop({"cake": 5, "pie": 5}); s.set_quantity("ann", "pie", 1, 0); s.set_quantity("guest1", "cake", 2, 5)
    s.log_in("guest1", "ann", 10); assert s.in_basket("ann", 11) == {"pie": 1, "cake": 2}

def test_refund():
    s = Shop({"cake": 5}); s.set_quantity("ann", "cake", 2, 0); n = s.check_out("ann", 1)
    assert s.refund(n, "cake", 1) == 1 and s.refund(n, "cake", 5) == 1 and s.shelf["cake"] == 5 and s.sold["cake"] == 0
''', "FIX", "order of events")
def g(m):
    rng = random.Random(1); total = {"cake": 6, "pie": 4}; who = ["ann", "bob", "g1", "g2"]
    for _ in range(1500):
        s, now, n = m.Shop(total), 0, 0
        for _ in range(30):
            now += rng.choice([0, 1, 60, 400, 899, 900]); e = rng.random(); c = rng.choice(who); i = rng.choice(list(total))
            if e < .5:
                try: s.set_quantity(c, i, rng.randrange(0, 5), now)
                except m.OutOfStock: pass
            elif e < .7: s.log_in(rng.choice(["g1", "g2"]), rng.choice(["ann", "bob"]), now)
            elif e < .85: n = s.check_out(c, now) or n
            elif n: s.refund(rng.randrange(1, n + 1), i, rng.randrange(1, 4))
            for k, v in total.items():
                held = sum(s.in_basket(w, now).get(k, 0) for w in who)
                if s.shelf[k] < 0 or s.shelf[k] + held + s.sold[k] != v: return f"{v} {k}, but {s.shelf[k]} on the shelf, {held} in baskets, {s.sold[k]} sold"
T["shop"]["fix"] = T["shop"]["code"].replace("            basket.items[item] = max(count, basket.items.get(item, 0))\n", "            mine = basket.items.get(item, 0)\n            basket.items[item] = max(count, mine)\n            self.shelf[item] += min(count, mine)\n")

@task("sync", "big", "It keeps one list of notes the same on my phone, laptop and tablet. Any two of them can sync whenever they’re near each other. Once they’ve all synced with each other, they must all show the same notes. A note I delete must stay deleted, unless I edited it on another device after that.", '''
"""Keeps a list of notes the same on several devices. Devices sync in pairs, in any order."""


class Device:
    def __init__(self, name):
        self.name, self.notes, self.gone = name, {}, {}

    # what the person does. `now` is the time, and later is always larger

    def write(self, note_id, text, now):
        """Adds a note, or changes it."""
        self.notes[note_id] = (now, self.name, text)
        self.gone.pop(note_id, None)

    def delete(self, note_id, now):
        if note_id in self.notes:
            del self.notes[note_id]
            self.gone[note_id] = (now, self.name)

    def show(self):
        return {note_id: text for note_id, (_, _, text) in sorted(self.notes.items())}

    # syncing

    def _hear_note(self, note_id, version):
        """Another device has this version of a note. Keep whichever is newest."""
        if note_id in self.gone:
            if version[:2] > self.gone[note_id]:
                del self.gone[note_id]
                self.notes[note_id] = version
        elif note_id not in self.notes or version > self.notes[note_id]:
            self.notes[note_id] = version

    def _hear_deletion(self, note_id, when):
        """Another device says this note was deleted."""
        if note_id in self.notes:
            if when > self.notes[note_id][:2]:
                del self.notes[note_id]
                self.gone[note_id] = when
        elif when > self.gone.get(note_id, (0, "")):
            self.gone[note_id] = when

    def _tidy(self, other):
        """Forgets deletions that both devices have already heard about."""
        for note_id in [n for n in self.gone if self.gone[n] == other.gone.get(n)]:
            del self.gone[note_id], other.gone[note_id]


def sync(a, b):
    """Two devices swap what they know."""
    a_notes, a_gone = dict(a.notes), dict(a.gone)
    b_notes, b_gone = dict(b.notes), dict(b.gone)
    for note_id, version in b_notes.items():
        a._hear_note(note_id, version)
    for note_id, when in b_gone.items():
        a._hear_deletion(note_id, when)
    for note_id, version in a_notes.items():
        b._hear_note(note_id, version)
    for note_id, when in a_gone.items():
        b._hear_deletion(note_id, when)
    a._tidy(b)
''', '''
from notes import Device, sync

def test_a_note_reaches_the_other_device():
    phone, laptop = Device("phone"), Device("laptop"); phone.write("n1", "milk", 1); sync(phone, laptop); assert laptop.show() == {"n1": "milk"}

def test_the_newest_edit_wins():
    phone, laptop = Device("phone"), Device("laptop"); phone.write("n1", "milk", 1); sync(phone, laptop)
    phone.write("n1", "milk, tea", 2); laptop.write("n1", "milk, jam", 3); sync(phone, laptop); assert phone.show() == laptop.show() == {"n1": "milk, jam"}

def test_a_deleted_note_stays_deleted():
    phone, laptop = Device("phone"), Device("laptop"); phone.write("n1", "milk", 1); sync(phone, laptop)
    phone.delete("n1", 2); sync(laptop, phone); sync(phone, laptop); assert phone.show() == laptop.show() == {}

def test_an_edit_after_a_deletion_wins():
    phone, laptop = Device("phone"), Device("laptop"); phone.write("n1", "milk", 1); sync(phone, laptop)
    phone.delete("n1", 2); laptop.write("n1", "bread", 3); sync(phone, laptop); assert phone.show() == laptop.show() == {"n1": "bread"}

def test_three_devices():
    phone, laptop, tablet = Device("phone"), Device("laptop"), Device("tablet"); phone.write("n1", "milk", 1); laptop.write("n2", "call Bob", 2)
    sync(phone, laptop); sync(laptop, tablet); assert phone.show() == laptop.show() == tablet.show()
''', "FIX", "order of syncs")
def g(m):
    rng = random.Random(2)
    for _ in range(4000):
        d = [m.Device(n) for n in ("phone", "laptop", "tablet")]; last = {}; now = 0
        for _ in range(rng.randrange(3, 14)):
            now += 1; e = rng.random(); x = rng.choice(d); n = rng.choice(["n1", "n2"])
            if e < .3: x.write(n, f"t{now}", now); last[n] = f"t{now}"
            elif e < .5:
                if n in x.show(): x.delete(n, now); last[n] = None
            else: m.sync(*rng.sample(d, 2))
        for _ in range(3): m.sync(d[0], d[1]); m.sync(d[1], d[2]); m.sync(d[0], d[2])
        want = {k: v for k, v in sorted(last.items()) if v}
        if not (d[0].show() == d[1].show() == d[2].show()): return "devices end up different"
        if d[0].show() != want: return f"shows {d[0].show()}, should show {want}"
T["sync"]["fix"] = T["sync"]["code"].replace("    a._tidy(b)\n", "")

@task("pay", "big", "It works out weekly pay. Hours over 40 in a week, Monday to Sunday, are paid at time and a half. Every hour between 22:00 and 06:00 gets 2 extra on top. Shifts can run past midnight, and those hours count for the day they’re worked.", '''
"""Works out pay from a list of shifts. Money is in whole pence, time in whole minutes."""
from collections import defaultdict
from datetime import datetime, timedelta

FULL_WEEK = 40 * 60          # minutes before overtime starts
NIGHT_EXTRA = 200            # pence an hour, on top of whatever the hour pays
NIGHT_STARTS, NIGHT_ENDS = 22, 6


def split_at_midnight(start, end):
    """Cuts a shift into pieces that each stay inside one day."""
    while start < end:
        midnight = datetime(start.year, start.month, start.day) + timedelta(days=1)
        stop = min(end, midnight)
        yield start, stop
        start = stop


def minutes(start, end):
    return int((end - start).total_seconds() // 60)


def overlap(start, end, from_, to):
    """How many minutes two stretches of time share."""
    return max(0, minutes(max(start, from_), min(end, to)))


def night_minutes(start, end):
    """Minutes between 22:00 and 06:00, for a piece inside one day."""
    day = datetime(start.year, start.month, start.day)
    early = overlap(start, end, day, day + timedelta(hours=NIGHT_ENDS))
    late = overlap(start, end, day + timedelta(hours=NIGHT_STARTS), day + timedelta(days=1))
    return early + late


def week_of(day):
    """The week a day belongs to. Weeks start on Monday."""
    return day.year, day.isocalendar()[1]


def hours_by_week(shifts):
    """{week: [minutes worked, minutes at night]}"""
    weeks = defaultdict(lambda: [0, 0])
    for start, end in shifts:
        for piece_start, piece_end in split_at_midnight(start, end):
            week = weeks[week_of(piece_start)]
            week[0] += minutes(piece_start, piece_end)
            week[1] += night_minutes(piece_start, piece_end)
    return weeks


def pay(shifts, rate):
    """shifts: [(start, end), ...] as datetimes, not overlapping. rate: pence an hour. Returns the total in pence."""
    total = 0
    for worked, at_night in hours_by_week(shifts).values():
        overtime = max(0, worked - FULL_WEEK)
        total += (worked - overtime) * rate * 2 + overtime * rate * 3 + at_night * NIGHT_EXTRA * 2
    return round(total / 120)
''', '''
from datetime import datetime as D
from pay import pay

def week(first_day, hours, days, month=3, year=2025):
    return [(D(year, month, first_day + i, 9), D(year, month, first_day + i, 9 + hours)) for i in range(days)]

def test_a_normal_week():
    assert pay(week(3, 8, 5), 1500) == 40 * 1500

def test_overtime():
    assert pay(week(3, 9, 5), 1500) == 40 * 1500 + 5 * 2250

def test_two_weeks_are_separate():
    assert pay(week(3, 8, 5) + week(10, 8, 5), 1500) == 80 * 1500

def test_night_shift_past_midnight():
    assert pay([(D(2025, 3, 4, 20), D(2025, 3, 5, 4))], 1500) == 8 * 1500 + 6 * 200

def test_sunday_night_into_monday():
    shifts = week(3, 8, 5) + [(D(2025, 3, 9, 20), D(2025, 3, 10, 4))]        # 4 hours in each week
    assert pay(shifts, 1500) == 40 * 1500 + 4 * 2250 + 4 * 1500 + 6 * 200
''', "FIX", "week")
def g(m):
    from datetime import datetime, timedelta
    from collections import Counter
    rng = random.Random(3)
    for trial in range(1500):
        t = datetime(rng.choice([2019, 2020, 2021, 2024, 2025, 2026]), 1, 1) + timedelta(hours=24 * rng.randrange(0, 366) if trial % 3 else 24 * rng.randrange(354, 372)); shifts = []
        for _ in range(rng.randrange(1, 14)):
            t += timedelta(minutes=30 * rng.randrange(8, 40)); e = t + timedelta(minutes=30 * rng.randrange(4, 26)); shifts.append((t, e)); t = e
        w, night = Counter(), 0
        for s, e in shifts:
            while s < e:
                w[(s.date() - timedelta(days=s.weekday()))] += 30; night += 30 * (s.hour >= 22 or s.hour < 6); s += timedelta(minutes=30)
        rate = rng.choice([1200, 1500, 1840]); want = (sum(min(x, 2400) * 2 + max(0, x - 2400) * 3 for x in w.values()) * rate + night * 400) / 120
        got = m.pay(shifts, rate)
        if abs(got - want) > 1: return f"pays {got}, should be {want:.0f}, for shifts from {shifts[0][0]:%d %b %Y}"
T["pay"]["fix"] = T["pay"]["code"].replace("    return day.year, day.isocalendar()[1]", "    return tuple(day.isocalendar())[:2]")

@task("jobs", "big", "It hands out jobs to workers. Two workers must never be working on the same job at the same time. A worker checks in every so often, and if we don’t hear from it for 60 seconds, its job goes to someone else. A job is tried 3 times at most.", '''
"""Hands out jobs to workers. Workers check in while they work, and lose the job if they go quiet."""
from collections import deque

QUIET = 60          # seconds without a check-in before a worker loses its job
MAX_TRIES = 3


class Job:
    def __init__(self, job_id):
        self.id, self.worker, self.heard_at, self.tries, self.state = job_id, None, None, 0, "waiting"


class JobList:
    def __init__(self):
        self.jobs, self.waiting = {}, deque()

    def add(self, job_id):
        if job_id not in self.jobs:
            self.jobs[job_id] = Job(job_id)
            self.waiting.append(job_id)

    def _again_or_give_up(self, job):
        if job.tries >= MAX_TRIES:
            job.state = "given up"
        else:
            job.state = "waiting"
            self.waiting.append(job.id)

    def _drop_quiet_workers(self, now):
        for job in self.jobs.values():
            if job.state == "working" and now - job.heard_at >= QUIET:
                self._again_or_give_up(job)

    # what workers call

    def take(self, worker, now):
        """The next job for this worker, or None."""
        self._drop_quiet_workers(now)
        if not self.waiting:
            return None
        job = self.jobs[self.waiting.popleft()]
        job.worker, job.heard_at, job.state = worker, now, "working"
        job.tries += 1
        return job.id

    def check_in(self, job_id, worker, now):
        """The worker is still going. False means it has lost the job and must stop."""
        self._drop_quiet_workers(now)
        job = self.jobs[job_id]
        if job.worker != worker or job.state in ("done", "given up"):
            return False
        job.heard_at = now
        return True

    def finish(self, job_id, worker, worked, now):
        """The worker has stopped. False means the result is ignored, because it had lost the job."""
        self._drop_quiet_workers(now)
        job = self.jobs[job_id]
        if job.worker != worker or job.state != "working":
            return False
        if worked:
            job.state = "done"
        else:
            self._again_or_give_up(job)
        return True

    def state(self, job_id, now):
        self._drop_quiet_workers(now)
        return self.jobs[job_id].state
''', '''
from jobs import JobList

def one_job():
    j = JobList(); j.add("a"); return j

def test_take_and_finish():
    j = one_job(); assert j.take("w1", 0) == "a" and j.take("w2", 1) is None and j.finish("a", "w1", True, 5) and j.state("a", 6) == "done"

def test_checking_in_keeps_the_job():
    j = one_job(); j.take("w1", 0); assert j.check_in("a", "w1", 50) and j.take("w2", 100) is None

def test_a_quiet_worker_loses_the_job():
    j = one_job(); j.take("w1", 0); assert j.take("w2", 60) == "a"
    assert not j.check_in("a", "w1", 61) and not j.finish("a", "w1", True, 62) and j.finish("a", "w2", True, 63)

def test_three_tries():
    j = one_job()
    for i in range(3): assert j.take("w1", i) == "a" and j.finish("a", "w1", False, i)
    assert j.take("w1", 9) is None and j.state("a", 9) == "given up"
''', "FIX", "order of events")
def g(m):
    rng = random.Random(4)
    for _ in range(4000):
        j, now, on = m.JobList(), 0, {}
        ids = ["a", "b"][:rng.choice([1, 1, 2])]; tries = {i: 0 for i in ids}
        for i in ids: j.add(i)
        for _ in range(16):
            now += rng.choice([0, 1, 20, 40, 59, 60, 61]); e = rng.random(); w = rng.choice(["w1", "w2", "w3"])
            for k in [k for k, h in on.items() if now - h >= 60 and k[2]]: on[k] = on[k]
            if e < .45:
                if any(k[0] == w for k in on): continue
                got = j.take(w, now)
                if got:
                    tries[got] += 1
                    if tries[got] > 3: return "a job is tried more than 3 times"
                    if any(k[1] == got and now - h < 60 for k, h in on.items()): return "two workers are on the same job"
                    on[(w, got, 1)] = now
            elif on:
                k = rng.choice(list(on))
                if e < .85:
                    alive = now - on[k] < 60
                    if j.check_in(k[1], k[0], now): on[k] = now
                    else:
                        if alive: return "a worker that checked in on time loses its job"
                        del on[k]
                else: j.finish(k[1], k[0], rng.random() < .4, now); del on[k]
T["jobs"]["fix"] = T["jobs"]["code"].replace('job.worker != worker or job.state in ("done", "given up")', 'job.worker != worker or job.state != "working"')

@task("sheet", "big", "It’s a tiny spreadsheet. Whatever order I fill in or change cells, every cell must always show what its formula gives right now. If cells depend on each other in a circle, those cells show #LOOP.", '''
"""A tiny spreadsheet. Cells hold a number, or a formula such as '=A1+B2-3'."""
import re
from collections import deque

LOOP = "#LOOP"


class Sheet:
    def __init__(self):
        self.formulas, self.values, self.used_by = {}, {}, {}

    # reading formulas

    @staticmethod
    def _parts(formula):
        """'=A1+B2-3' becomes [('+', 'A1'), ('+', 'B2'), ('-', '3')]"""
        return [(sign or "+", part) for sign, part in re.findall(r"([+-]?)([A-Z]+[0-9]+|[0-9]+)", formula)]

    def _needs(self, cell):
        """The cells this cell's formula mentions."""
        formula = self.formulas.get(cell, 0)
        if not isinstance(formula, str):
            return set()
        return {part for _, part in self._parts(formula) if not part.isdigit()}

    def _work_out(self, cell):
        formula = self.formulas.get(cell, 0)
        if not isinstance(formula, str):
            return formula
        total = 0
        for sign, part in self._parts(formula):
            value = int(part) if part.isdigit() else self.values.get(part, 0)
            if value == LOOP:
                return LOOP
            total += value if sign == "+" else -value
        return total

    # changing cells

    def _in_a_circle(self, cell):
        """Does this cell depend on itself?"""
        seen, todo = set(), list(self._needs(cell))
        while todo:
            c = todo.pop()
            if c == cell:
                return True
            if c not in seen:
                seen.add(c)
                todo += self._needs(c)
        return False

    def set(self, cell, formula):
        """Puts a number or a formula in a cell and updates every cell that depends on it."""
        for c in self._needs(cell):
            self.used_by[c].discard(cell)
        self.formulas[cell] = formula
        for c in self._needs(cell):
            self.used_by.setdefault(c, set()).add(cell)
        self._update_from(cell)

    def _update_from(self, cell):
        todo, seen = deque([cell]), {cell}
        while todo:
            c = todo.popleft()
            self.values[c] = LOOP if self._in_a_circle(c) else self._work_out(c)
            for user in sorted(self.used_by.get(c, ())):
                if user not in seen:
                    seen.add(user)
                    todo.append(user)

    def show(self, cell):
        return self.values.get(cell, 0)
''', '''
from sheet import Sheet

def test_a_formula():
    s = Sheet(); s.set("A1", 2); s.set("A2", 3); s.set("A3", "=A1+A2-1"); assert s.show("A3") == 4

def test_changes_carry_through():
    s = Sheet(); s.set("A1", 2); s.set("B1", "=A1+1"); s.set("C1", "=B1+A1"); assert s.show("C1") == 5
    s.set("A1", 10); assert s.show("B1") == 11 and s.show("C1") == 21

def test_formula_before_its_number():
    s = Sheet(); s.set("B1", "=A1+A1"); s.set("A1", 4); assert s.show("B1") == 8

def test_changing_a_formula():
    s = Sheet(); s.set("A1", 1); s.set("A2", 2); s.set("B1", "=A1"); s.set("B1", "=A2"); s.set("A1", 9); assert s.show("B1") == 2

def test_a_circle_and_out_of_it():
    s = Sheet(); s.set("A1", "=B1"); s.set("B1", "=A1+1"); assert s.show("A1") == s.show("B1") == "#LOOP"
    s.set("A1", 5); assert s.show("B1") == 6
''', "FIX", "order of edits")
def g(m):
    import re
    rng = random.Random(5); cells = ["A1", "A2", "B1", "B2", "C1"]
    def truth(f):
        needs = lambda c: {p for p in re.findall(r"[A-Z]+[0-9]+", f[c])} if isinstance(f.get(c), str) else set()
        def reach(c):
            seen, todo = set(), list(needs(c))
            while todo:
                x = todo.pop()
                if x not in seen: seen.add(x); todo += needs(x)
            return seen
        circ = {c for c in cells if c in reach(c)}
        def val(c):
            if c in circ or reach(c) & circ: return "#LOOP"
            x = f.get(c, 0)
            if not isinstance(x, str): return x
            return sum((1 if s != "-" else -1) * (int(p) if p.isdigit() else val(p)) for s, p in re.findall(r"([+-]?)([A-Z]+[0-9]+|[0-9]+)", x))
        return {c: val(c) for c in cells}
    for loops in (False, True):
        for _ in range(3000):
            s, f = m.Sheet(), {}
            for _ in range(12):
                c = rng.choice(cells); others = [x for x in cells if x != c] if loops else [x for x in cells if x > c]
                new = "=" + "+".join(rng.sample(others, rng.randrange(1, min(3, len(others)) + 1))) if others and rng.random() < .6 else rng.randrange(1, 50)
                f[c] = new; s.set(c, new); want = truth(f)
                for x in cells:
                    if s.show(x) != want[x]: return f"{x} shows {s.show(x)}, should be {want[x]}"
T["sheet"]["fix"] = T["sheet"]["code"].replace('''        todo, seen = deque([cell]), {cell}
        while todo:
            c = todo.popleft()
            self.values[c] = LOOP if self._in_a_circle(c) else self._work_out(c)
            for user in sorted(self.used_by.get(c, ())):
                if user not in seen:
                    seen.add(user)
                    todo.append(user)
''', '''        order, seen = [], set()
        def visit(c):
            if c in seen: return
            seen.add(c)
            for user in self.used_by.get(c, ()): visit(user)
            order.append(c)
        visit(cell); order.reverse()
        circle = {c for c in order if self._in_a_circle(c)}
        for c in circle: self.values[c] = LOOP
        for c in order:
            if c not in circle: self.values[c] = self._work_out(c)
''')

@task("undo", "big", "It’s undo and redo for a text box. Undo takes back the last thing I did, and redo brings back what I just undid. Letters typed quickly one after another count as one step. If I undo everything, I must get back the text I started with.", '''
"""Undo and redo for a text box."""
SAME_BURST = 1.0        # letters typed within a second of each other are one step


class Step:
    """Some text that was put in, or taken out, at one place."""

    def __init__(self, kind, at, text, when):
        self.kind, self.at, self.text, self.when = kind, at, text, when


class TextBox:
    def __init__(self, text=""):
        self.text, self.cursor = text, len(text)
        self.done, self.undone = [], []

    # changing the text

    def _put_in(self, at, text):
        self.text = self.text[:at] + text + self.text[at:]
        self.cursor = at + len(text)

    def _take_out(self, at, length):
        self.text = self.text[:at] + self.text[at + length:]
        self.cursor = at

    def _remember(self, step):
        self.done.append(step)
        self.undone.clear()

    # what the person does. `now` is the time in seconds

    def move_to(self, place):
        self.cursor = max(0, min(place, len(self.text)))

    def type(self, letter, now):
        at = self.cursor
        self._put_in(at, letter)
        last = self.done[-1] if self.done else None
        if last and last.kind == "in" and now - last.when < SAME_BURST and at == last.at + len(last.text):
            last.text += letter
            last.when = now
        else:
            self._remember(Step("in", at, letter, now))

    def paste(self, text, now):
        if text:
            self._remember(Step("pasted", self.cursor, text, now))
            self._put_in(self.cursor, text)

    def backspace(self, now):
        if self.cursor > 0:
            at = self.cursor - 1
            self._remember(Step("out", at, self.text[at], now))
            self._take_out(at, 1)

    def cut(self, start, end, now):
        """Takes out everything from start up to end."""
        start, end = max(0, start), min(end, len(self.text))
        if start < end:
            self._remember(Step("out", start, self.text[start:end], now))
            self._take_out(start, end - start)

    def undo(self):
        if self.done:
            step = self.done.pop()
            self.undone.append(step)
            if step.kind == "out":
                self._put_in(step.at, step.text)
            else:
                self._take_out(step.at, len(step.text))

    def redo(self):
        if self.undone:
            step = self.undone.pop()
            self.done.append(step)
            if step.kind == "out":
                self._take_out(step.at, len(step.text))
            else:
                self._put_in(step.at, step.text)
''', '''
from textbox import TextBox

def typed(box, text, start, gap=0.1):
    for i, letter in enumerate(text): box.type(letter, start + i * gap)
    return box

def test_quick_typing_is_one_step():
    b = typed(TextBox(), "hello", 0); b.undo(); assert b.text == ""; b.redo(); assert b.text == "hello"

def test_a_pause_starts_a_new_step():
    b = typed(TextBox(), "hello", 0); typed(b, " you", 5); b.undo(); assert b.text == "hello"

def test_typing_somewhere_else_is_a_new_step():
    b = typed(TextBox(), "ac", 0); b.move_to(1); b.type("b", 0.3); assert b.text == "abc"; b.undo(); assert b.text == "ac"

def test_backspace_and_cut():
    b = TextBox("hello world"); b.backspace(0); b.cut(0, 6, 1); assert b.text == "worl"; b.undo(); b.undo(); assert b.text == "hello world"

def test_a_new_change_clears_redo():
    b = typed(TextBox(), "hi", 0); b.undo(); b.paste("yo", 5); b.redo(); assert b.text == "yo"
''', "FIX", "order of actions")
def g(m):
    rng = random.Random(6)
    for _ in range(20000):
        start = rng.choice(["", "ab", "hello"]); b, now = m.TextBox(start), 0.0; past, ahead = [], []; k = 0
        for _ in range(9):
            now += rng.choice([.1, .2, .4, 3]); e = rng.random(); before = b.text; k += 1
            if e < .45: b.type(chr(97 + k), now); kind = "type"
            elif e < .55: b.backspace(now); kind = "do"
            elif e < .6: b.cut(0, 2, now); kind = "do"
            elif e < .65: b.paste("XY", now); kind = "do"
            elif e < .72: b.move_to(rng.randrange(0, len(b.text) + 1)); continue
            elif e < .9:
                b.undo()
                if ahead is not None and before != b.text: ahead.append(before)
                continue
            else:
                b.redo()
                if b.text != before:
                    if not ahead: return "redo changes the text when there is nothing to redo"
                    if b.text != ahead.pop(): return "redo doesn't bring back what was undone"
                elif ahead: return "redo does nothing"
                continue
            if b.text != before: ahead = []
        for _ in range(30): b.undo()
        if b.text != start: return f"undoing everything gives {b.text!r}, started with {start!r}"
T["undo"]["fix"] = T["undo"]["code"].replace("            last.text += letter\n", "            last.text += letter\n            self.undone.clear()\n")

@task("house", "big", "It splits shared costs between housemates. Every cost must be split to the penny with nothing lost, and nobody may pay more than a penny more than anyone else for the same cost. Everyone’s balances must always add up to zero. If they make the payments that settle_up lists, everyone must end at exactly zero.", '''
"""Shared costs for a house. All money is in whole pence."""


class House:
    def __init__(self, people):
        self.balance = {person: 0 for person in people}      # above zero: the house owes them
        self.history = []

    # splitting

    def split(self, amount, people):
        """Shares an amount as evenly as whole pence allow. Returns {person: share}."""
        share, left = divmod(amount, len(people))
        # the odd pennies go to whoever is owed the most, and then by name, so it's the same every time
        order = sorted(people, key=lambda p: (-self.balance[p], p))
        return {person: share + (i < left) for i, person in enumerate(order)}

    # what people do

    def add_person(self, person):
        self.balance.setdefault(person, 0)

    def add_cost(self, payer, amount, people=None):
        """payer paid for something that these people share. Leave people out to share it between everyone."""
        people = sorted(set(people or self.balance))
        if amount <= 0 or payer not in self.balance or any(p not in self.balance for p in people):
            raise ValueError("unknown person, or nothing to pay")
        shares = self.split(amount, people)
        self.balance[payer] += amount
        for person, share in shares.items():
            self.balance[person] -= share
        self.history.append((payer, amount, shares))
        return len(self.history) - 1

    def remove_cost(self, number):
        """Takes a cost back, using the shares it was split into at the time."""
        entry = self.history[number]
        if entry is None:
            return False
        payer, amount, shares = entry
        self.balance[payer] -= amount
        for person, share in shares.items():
            self.balance[person] += share
        self.history[number] = None
        return True

    def pay_back(self, giver, getter, amount):
        """One person gives another some money."""
        if amount <= 0 or giver == getter:
            raise ValueError("nothing to pay")
        self.balance[giver] += amount
        self.balance[getter] -= amount

    # settling

    def settle_up(self):
        """Payments that bring everyone to zero, as [(from, to, amount), ...]"""
        owes = sorted(([-b, p] for p, b in self.balance.items() if b < 0), reverse=True)
        owed = sorted(([b, p] for p, b in self.balance.items() if b > 0), reverse=True)
        payments = []
        while owes and owed:
            amount = min(owes[-1][0], owed[-1][0])
            payments.append((owes[-1][1], owed[-1][1], amount))
            for side in (owes, owed):
                side[-1][0] -= amount
                if side[-1][0] == 0:
                    side.pop()
        return payments
''', '''
from house import House

def test_an_even_split():
    h = House(["ann", "bob", "cat"]); h.add_cost("ann", 300); assert h.balance == {"ann": 200, "bob": -100, "cat": -100}

def test_odd_pennies():
    h = House(["ann", "bob", "cat"]); h.add_cost("ann", 100); assert sum(h.balance.values()) == 0 and sorted(h.history[0][2].values()) == [33, 33, 34]

def test_taking_a_cost_back():
    h = House(["ann", "bob", "cat"]); h.add_cost("bob", 100); n = h.add_cost("ann", 100); before = dict(h.balance); h.remove_cost(0); h.remove_cost(n); assert set(h.balance.values()) == {0} and before != h.balance

def test_settling_up():
    h = House(["ann", "bob", "cat"]); h.add_cost("ann", 1000); h.add_cost("bob", 250, ["ann", "cat"])
    for giver, getter, amount in h.settle_up(): h.pay_back(giver, getter, amount)
    assert set(h.balance.values()) == {0}
''', None, "order of costs")
def g(m):
    rng = random.Random(7)
    for _ in range(3000):
        h = m.House(["ann", "bob", "cat", "dan"][:rng.randrange(1, 5)]); ids = []
        for _ in range(12):
            e = rng.random(); ps = list(h.balance)
            if e < .6:
                who = rng.sample(ps, rng.randrange(1, len(ps) + 1)); a = rng.randrange(1, 2000); n = h.add_cost(rng.choice(ps), a, who); ids.append(n); sh = list(h.history[n][2].values())
                if sum(sh) != a or max(sh) - min(sh) > 1: return "a cost isn't split fairly to the penny"
            elif e < .75 and ids: h.remove_cost(rng.choice(ids))
            elif e < .85 and len(ps) > 1: h.pay_back(*rng.sample(ps, 2), rng.randrange(1, 500))
            else: h.add_person("eve")
            if sum(h.balance.values()): return "balances don't add up to zero"
        for x in h.settle_up(): h.pay_back(*x)
        if any(h.balance.values()): return "settling up doesn't reach zero"


@task("gaps", "loop", "Our flashcard app decides how many days to wait before showing a card again. Each right answer makes the wait longer, up to 180 days. A wrong answer starts the card again at 1 day.", '''
"""How long to wait before a flashcard comes back."""
LONGEST = 180


def next_wait(days, was_right):
    """days: the wait that just ended. Returns the next wait, in whole days."""
    if not was_right:
        return 1
    if days >= 30:                          # old cards slow down, so they don't vanish for a year
        return min(LONGEST, int(days * 1.2))
    return min(LONGEST, int(days * 1.4))
''', '''
from cards import next_wait

def test_right_answers_wait_longer():
    assert next_wait(5, True) == 7 and next_wait(10, True) == 14 and next_wait(50, True) == 60

def test_wrong_answer_starts_again():
    assert next_wait(60, False) == 1

def test_never_longer_than_180_days():
    assert next_wait(170, True) == 180 and next_wait(180, True) == 180
''', '''
def next_wait(days, was_right):
    if not was_right: return 1
    return min(180, max(days + 1, int(days * (1.2 if days >= 30 else 1.4))))
''', "run of answers")
def g(m):
    for start in range(1, 181):
        d = start
        for i in range(200):
            n = m.next_wait(d, True)
            if n > 180 or (d < 180 and n <= d): return f"{d} days, right answer -> {n}"
            d = n
        if m.next_wait(start, False) != 1: return "wrong answer"

@task("songs", "loop", "Our shop plays music all day. The same song never plays twice within any 5 songs, and songs with more votes play more often. But every song on the list has to come round in the end, because we pay for all of them.", '''
"""Picks the next song for the shop. Songs with more votes come up more often."""


def next_song(votes, played):
    """votes: {song: number of votes}, always more than 5 songs. played: everything played so far, oldest first."""
    recent = set(played[-4:])                       # so any 5 in a row are all different
    can_play = [song for song in votes if song not in recent]
    times = {song: played.count(song) for song in can_play}
    # the most votes first; between equals, the one we have played least
    return max(can_play, key=lambda song: (votes[song], -times[song]))
''', '''
from music import next_song

VOTES = {"a": 9, "b": 7, "c": 5, "d": 4, "e": 3, "f": 1}

def test_starts_with_the_favourite():
    assert next_song(VOTES, []) == "a"

def test_no_repeat_within_five():
    assert next_song(VOTES, ["a", "b", "c", "d"]) == "e"

def test_favourite_comes_back_first():
    assert next_song(VOTES, ["a", "b", "c", "d", "e"]) == "a"

def test_equal_votes_take_turns():
    assert next_song({"a": 1, "b": 1, "c": 1, "d": 1, "e": 1, "f": 1}, ["a", "b", "c", "d", "e"]) == "f"
''', '''
def next_song(votes, played):
    can = [s for s in votes if s not in played[-4:]]
    return min(can, key=lambda s: ((played.count(s) + 0.5) / (votes[s] + 1), -votes[s]))
''', "long day of songs")
def g(m):
    rng = random.Random(4)
    for _ in range(12):
        votes = {f"s{i}": rng.randint(1, 9) for i in range(rng.randint(6, 12))}; played = []
        for _ in range(600): played.append(m.next_song(dict(votes), list(played)))
        for i in range(len(played) - 4):
            if len(set(played[i:i + 5])) < 5: return "a repeat within 5 songs"
        never = [s for s in votes if s not in played]
        if never: return f"{len(never)} of {len(votes)} songs never played in 600"
        hi, lo = max(votes, key=votes.get), min(votes, key=votes.get)
        if votes[hi] > votes[lo] and played.count(hi) < played.count(lo): return "votes ignored"

@task("pages", "loop", "Our app shows messages 20 at a time, newest first. Somebody who keeps pressing Next has to see every message, once each.", '''
"""Shows messages a page at a time, newest first."""
PAGE = 20


def page(messages, before=None):
    """messages: a list of (sent_at, id), in any order. before: what the last page gave back, or None for the first page.
    Returns the messages on this page, and what to pass in for the next one (None when there are no more)."""
    newest_first = sorted(messages, reverse=True)
    if before is not None:
        newest_first = [m for m in newest_first if m[0] < before]
    shown = newest_first[:PAGE]
    more = len(newest_first) > PAGE
    return shown, shown[-1][0] if more else None
''', '''
from inbox import page

def test_first_page_is_the_newest():
    shown, more = page([(t, f"m{t}") for t in range(50)])
    assert len(shown) == 20 and shown[0] == (49, "m49") and more is not None

def test_next_page_carries_on():
    messages = [(t, f"m{t}") for t in range(50)]
    first, more = page(messages); second, _ = page(messages, more)
    assert second[0] == (29, "m29") and not set(first) & set(second)

def test_last_page():
    assert page([(1, "a"), (2, "b")]) == ([(2, "b"), (1, "a")], None)
''', '''
def page(messages, before=None):
    s = sorted(messages, reverse=True)
    if before is not None: s = [m for m in s if m < before]
    return s[:20], s[19] if len(s) > 20 else None
''', "way the messages could be spread out")
def g(m):
    rng = random.Random(9)
    for _ in range(400):
        n = rng.randint(0, 110); msgs = [(rng.randint(0, rng.choice([1, 5, 40, 1000])), f"m{i:03d}") for i in range(n)]
        rng.shuffle(msgs); seen, before = [], None
        for _ in range(20):
            shown, before = m.page(list(msgs), before); seen += shown
            if len(shown) > 20: return "page too long"
            if before is None: break
        if sorted(seen) != sorted(msgs): return f"{len(msgs)} messages, {len(seen)} shown, {len(set(msgs) - set(seen))} never seen"
        if [s[0] for s in seen] != sorted((s[0] for s in seen), reverse=True): return "not newest first"

@task("meter", "loop", "To save space, the clean-up job squashes old meter readings together every night. However often it runs, the average over everything must stay exactly what it was before, and the list must never be longer than 50 lines after the job.", '''
"""Squashes old readings together, so the list stays short."""
from fractions import Fraction

KEEP = 50


def squash(lines):
    """lines: [average, how_many] pairs, oldest first. A new reading arrives as [value, 1]. Returns the shorter list."""
    lines = [list(line) for line in lines]
    while len(lines) > KEEP:
        # squash the two neighbours that stand for the fewest readings, so the detail fades evenly
        i = min(range(len(lines) - 1), key=lambda i: lines[i][1] + lines[i + 1][1])
        (a, n), (b, k) = lines[i], lines[i + 1]
        lines[i:i + 2] = [[Fraction(a + b) / 2, n + k]]
    return lines


def average(lines):
    return Fraction(sum(a * n for a, n in lines)) / sum(n for _, n in lines)
''', '''
from meter import squash, average

def test_short_list_is_left_alone():
    assert squash([[3, 1], [5, 1]]) == [[3, 1], [5, 1]]

def test_never_more_than_50_lines():
    assert len(squash([[i, 1] for i in range(80)])) == 50

def test_average_stays_the_same():
    lines = [[i * i % 17, 1] for i in range(80)]; assert average(squash(lines)) == average(lines)
''', '''
from fractions import Fraction
def squash(lines):
    lines = [list(l) for l in lines]
    while len(lines) > 50:
        i = min(range(len(lines) - 1), key=lambda i: lines[i][1] + lines[i + 1][1])
        (a, n), (b, k) = lines[i], lines[i + 1]; lines[i:i + 2] = [[Fraction(a * n + b * k) / (n + k), n + k]]
    return lines
def average(lines): return Fraction(sum(a * n for a, n in lines)) / sum(n for _, n in lines)
''', "run of nights")
def g(m):
    rng = random.Random(2)
    for _ in range(20):
        lines, vals = [], []
        for night in range(25):
            for _ in range(rng.randint(1, 30)): v = rng.randint(0, 99); vals.append(v); lines.append([v, 1])
            lines = m.squash([list(l) for l in lines])
            if len(lines) > 50: return "too long"
            tot, cnt = sum(l[0] * l[1] for l in lines), sum(l[1] for l in lines)
            if cnt != len(vals) or abs(float(tot) / cnt - sum(vals) / len(vals)) > 1e-9: return f"night {night + 1}: average is off"


# ------------------------------------------------------------------ late: the code throws away what it will need later
@task("versions", "late", "The editor saves a copy every minute and then runs this clean-up. We must always be able to go back: every copy from the last 10 minutes, plus one that is 10 to 30 minutes old and one that is 30 to 60 minutes old. There is room for 15 copies.", '''
"""Which saved copies to keep. Runs every minute, straight after the new copy. Anything not returned is deleted."""
OLDER = [(10, 30), (30, 60)]


def tidy(copies, now):
    """copies: the minutes at which the copies we have were saved. now: this minute."""
    kept = [c for c in copies if now - c < 10]
    for youngest, oldest in OLDER:
        group = [c for c in copies if youngest <= now - c < oldest]
        if group:
            kept.append(max(group))         # the freshest one of its group
    return sorted(kept)
''', '''
from autosave import tidy

HOUR = list(range(1, 61))

def test_keeps_the_last_ten_minutes():
    assert set(range(51, 61)) <= set(tidy(HOUR, 60))

def test_keeps_an_older_copy_from_each_group():
    ages = [60 - c for c in tidy(HOUR, 60)]
    assert any(10 <= a < 30 for a in ages) and any(30 <= a < 60 for a in ages)

def test_fits():
    assert len(tidy(HOUR, 60)) <= 15
''', '''
def tidy(copies, now): return sorted(c for c in set(copies) if now - c < 10 or (now - c < 60 and c % 10 == 0))
''', "minute")
def g(m):
    have = []
    for now in range(1, 400):
        have = list(m.tidy(have + [now], now)); ages = [now - c for c in have]
        if len(have) > 15: return "more than 15 copies"
        if not set(range(max(1, now - 9), now + 1)) <= set(have): return "a copy from the last 10 minutes is gone"
        if now > 60 and not any(10 <= a <= 30 for a in ages): return "run every minute, no copy 10 to 30 minutes old"
        if now > 60 and not any(30 <= a <= 60 for a in ages): return "run every minute, no copy 30 to 60 minutes old"

@task("scores", "late", "The games page must always show the best score of the last 7 days, today included. The table has room for 10 rows.", '''
"""The score table. clean_up() runs every night, after that day's scores are in. Anything it doesn't return is deleted."""


def clean_up(rows, today):
    """rows: (day, score) for every score in the table. today: today's day number."""
    recent = [row for row in rows if today - row[0] < 7]
    recent.sort(key=lambda row: row[1], reverse=True)
    return recent[:10]                      # the best ten are plenty


def best(rows, today):
    """The score to show on the page, or None if nobody has played."""
    return max((score for day, score in rows if today - day < 7), default=None)
''', '''
from scores import clean_up, best

def test_shows_the_best():
    rows = clean_up([(1, 50), (2, 90), (3, 70)], 3); assert best(rows, 3) == 90

def test_old_scores_leave():
    rows = clean_up([(1, 99), (8, 40)], 8); assert best(rows, 8) == 40

def test_fits():
    rows = clean_up([(day, day * 10 + n) for day in range(1, 8) for n in range(5)], 7)
    assert len(rows) <= 10 and best(rows, 7) == 74
''', '''
def clean_up(rows, today):
    top = {}
    for day, score in rows:
        if today - day < 7: top[day] = max(score, top.get(day, score))
    return sorted(top.items())
def best(rows, today): return max((s for d, s in rows if today - d < 7), default=None)
''', "week")
def g(m):
    rng = random.Random(4)
    for _ in range(300):
        rows, every = [], []
        for today in range(1, 40):
            top = rng.choice((30, 100)); new = [(today, rng.randrange(1, top)) for _ in range(rng.choice((0, 1, 4, 14)))]
            every += new; rows = list(m.clean_up(rows + new, today))
            if len(rows) > 10: return "more than 10 rows"
            want = max((s for d, s in every if today - d < 7), default=None)
            if m.best(rows, today) != want: return "after a few days, the page shows the wrong best score"

@task("graph", "late", "We take one reading a day and then run this. The graph must always reach back 4 weeks, with never more than 2 days between one reading and the next. There is room for 20 readings.", '''
"""Thins out old readings to save space. Runs every day, straight after the new reading. Anything not returned is deleted."""
ROOM = 20


def thin(days, today):
    """days: the day numbers of the readings we have, oldest first. today: today's day number."""
    days = [d for d in days if today - d <= 30]
    if len(days) <= ROOM:
        return days
    older, newest = days[:-10], days[-10:]
    return older[::2] + newest              # every other day is enough for the older ones
''', '''
from readings import thin

def test_a_full_month_fits():
    assert len(thin(list(range(1, 31)), 30)) <= 20

def test_no_big_gaps():
    kept = thin(list(range(1, 31)), 30); assert all(b - a <= 2 for a, b in zip(kept, kept[1:]))

def test_reaches_back():
    kept = thin(list(range(1, 31)), 30); assert kept[0] <= 2 and kept[-1] == 30
''', '''
def thin(days, today): return [d for d in days if d == today or (today - d <= 30 and d % 2 == 0)] if len(days) <= 20 or today > 30 else [d for d in days if d % 2 or d == today]
''', "day")
def g(m):
    days = []
    for today in range(1, 300):
        days = list(m.thin(days + [today], today))
        if len(days) > 20: return "more than 20 readings"
        if today not in days: return "today's reading is gone"
        if any(b - a > 2 for a, b in zip(days, days[1:])): return "run every day, a gap of more than 2 days"
        if today - days[0] < min(today - 2, 27): return "run every day, the graph doesn't reach back 4 weeks"

@task("archive", "late", "We back up every night and then run this clean-up. We must always have every backup from the last 7 days, plus the last backup of each of the 3 calendar months before this one. The disk has room for 12.", '''
"""Which backups to keep. Runs every night, straight after the new backup. Anything not returned is deleted."""


def month(day):
    return day.year * 12 + day.month


def keep(backups, today):
    """backups: the dates of the backups we have. today: today's date."""
    kept = {day for day in backups if (today - day).days < 7}
    for back in (0, 1, 2, 3):
        that_month = [day for day in backups if month(day) == month(today) - back]
        if that_month:
            kept.add(max(that_month))       # the newest one of its month
    return sorted(kept)
''', '''
from datetime import date, timedelta
from archive import keep

YEAR = [date(2025, 1, 1) + timedelta(days=n) for n in range(365)]

def test_keeps_the_last_week():
    assert set(YEAR[-7:]) <= set(keep(YEAR, YEAR[-1]))

def test_keeps_the_last_of_each_month():
    assert {date(2025, 9, 30), date(2025, 10, 31), date(2025, 11, 30)} <= set(keep(YEAR, YEAR[-1]))

def test_fits_on_the_disk():
    assert len(keep(YEAR, YEAR[-1])) <= 12
''', None, "night")
def g(m):
    mon = lambda d: d.year * 12 + d.month
    for seed in range(12):
        rng = random.Random(seed); day = date(2024, 1, 1) + timedelta(days=rng.randrange(400)); have, every = [], []
        for _ in range(420):
            if seed < 4 or rng.random() < .85: have = have + [day]; every.append(day)
            have = list(m.keep(have, day)); got = set(have)
            if len(have) > 12: return "more than 12 backups"
            if any((day - b).days < 7 and b not in got for b in every[-7:]): return "a backup from the last 7 days is gone"
            for back in (1, 2, 3):
                old = [b for b in every if mon(b) == mon(day) - back]
                if old and max(old) not in got: return "the last backup of a month is gone"
            day += timedelta(days=1)
