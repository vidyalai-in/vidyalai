from datetime import datetime, timedelta, timezone


class Clock:
    """The only place that reads the time, so tests can set it."""

    def now(self):
        return datetime.now(timezone.utc)

    def today(self):
        return self.now().date()


class FixedClock(Clock):
    def __init__(self, text):
        self._now = datetime.fromisoformat(text).replace(tzinfo=timezone.utc)

    def now(self):
        return self._now

    def advance(self, **delta):
        self._now += timedelta(**delta)


def stamp(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")
