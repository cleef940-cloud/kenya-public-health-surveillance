"""WHO epidemiological-week helpers.

WHO African Region IDSR weeks run Monday to Sunday. Week numbering follows the
MMWR calendar shifted by one day: week 1 begins on the Monday after the Sunday
that starts the MMWR week containing 4 January. This matches ISO-8601 weeks
except in years when 4 January falls on a Sunday.
"""

from __future__ import annotations

from datetime import date, timedelta


def who_week1_monday(year: int) -> date:
    jan4 = date(year, 1, 4)
    # Sunday on or before 4 January (MMWR week start).
    sunday = jan4 - timedelta(days=(jan4.weekday() + 1) % 7)
    return sunday + timedelta(days=1)


def who_week_start(year: int, week: int) -> date:
    if week < 1 or week > 53:
        raise ValueError(f"Epidemiological week out of range: {year}W{week}")
    start = who_week1_monday(year) + timedelta(weeks=week - 1)
    # A 53rd week is valid only when it still belongs to this epi year.
    next_year_start = who_week1_monday(year + 1)
    if start >= next_year_start:
        raise ValueError(f"{year} has no epidemiological week {week}")
    return start


def who_weeks_in_year(year: int) -> int:
    start = who_week1_monday(year)
    nxt = who_week1_monday(year + 1)
    return (nxt - start).days // 7
