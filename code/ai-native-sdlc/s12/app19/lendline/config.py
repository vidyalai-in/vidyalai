from dataclasses import dataclass, field


@dataclass
class Config:
    loan_days: int = 21
    max_loans: int = 10
    max_holds: int = 8
    fine_per_day_cents: int = 25
    block_at_cents: int = 1000          # no new loans once this much is owed
    hold_ready_days: int = 7
    hold_refresh_ms: int = 30_000       # how often the member app asks for the state of a hold while it is open
    reminder_days: int = 2              # a reminder goes out this long before the due date
    notice_days: int = 7                # an overdue notice goes out this long after it
    library_utc_offset: int = -5        # hours; the library keeps the same clock all year
    closed_weekdays: tuple = (6,)       # Monday is 0, so the library is closed on Sundays
    closed_dates: set = field(default_factory=set)   # extra closed days, as datetime.date

    def is_open(self, day):
        return day.weekday() not in self.closed_weekdays and day not in self.closed_dates
