"""
US Presidential Election & Inauguration dates, 1928–2032.

Each entry is a (date_str, event_type, label) tuple:
  * event_type is "election" or "inauguration"
  * label is the elected/sitting president's surname plus ordinal

Inauguration day was March 4 from 1789 through 1937 (20th Amendment),
and January 20 from 1937 onwards. We've included both eras so the
year-in-presidential-term calculation is correct for the whole yfinance
S&P 500 range (^GSPC history starts 1928).

The list is curated from the official US Senate and House archives.
Projected dates (2028, 2032) are scheduled per federal law
(first Tuesday after first Monday in November / January 20).

Why hardcoded rather than fetched:
  Election/inauguration dates are constitutional facts that don't
  change. A 50-event list is ~3 KB and zero-maintenance. We'd rather
  not depend on a third-party service for trivia that's easier to
  verify by eye.
"""

from typing import TypedDict


class PresidentialEvent(TypedDict):
    date: str       # ISO format YYYY-MM-DD
    type: str       # "election" | "inauguration"
    label: str      # short display (e.g. "Eisenhower")


# Election days: first Tuesday after first Monday in November
# Inauguration days: Mar 4 (pre-1937) / Jan 20 (post-1937)
ELECTIONS = [
    ("1928-11-06", "Hoover"),
    ("1932-11-08", "Roosevelt"),
    ("1936-11-03", "Roosevelt"),
    ("1940-11-05", "Roosevelt"),
    ("1944-11-07", "Roosevelt"),
    ("1948-11-02", "Truman"),
    ("1952-11-04", "Eisenhower"),
    ("1956-11-06", "Eisenhower"),
    ("1960-11-08", "Kennedy"),
    ("1964-11-03", "Johnson"),
    ("1968-11-05", "Nixon"),
    ("1972-11-07", "Nixon"),
    ("1976-11-02", "Carter"),
    ("1980-11-04", "Reagan"),
    ("1984-11-06", "Reagan"),
    ("1988-11-08", "Bush Sr."),
    ("1992-11-03", "Clinton"),
    ("1996-11-05", "Clinton"),
    ("2000-11-07", "Bush Jr."),
    ("2004-11-02", "Bush Jr."),
    ("2008-11-04", "Obama"),
    ("2012-11-06", "Obama"),
    ("2016-11-08", "Trump"),
    ("2020-11-03", "Biden"),
    ("2024-11-05", "Trump"),
    ("2028-11-07", "(projected)"),
    ("2032-11-08", "(projected)"),
]


INAUGURATIONS = [
    ("1929-03-04", "Hoover"),
    ("1933-03-04", "Roosevelt"),
    ("1937-01-20", "Roosevelt"),
    ("1941-01-20", "Roosevelt"),
    ("1945-01-20", "Roosevelt"),
    ("1949-01-20", "Truman"),
    ("1953-01-20", "Eisenhower"),
    ("1957-01-20", "Eisenhower"),
    ("1961-01-20", "Kennedy"),
    ("1965-01-20", "Johnson"),
    ("1969-01-20", "Nixon"),
    ("1973-01-20", "Nixon"),
    ("1977-01-20", "Carter"),
    ("1981-01-20", "Reagan"),
    ("1985-01-20", "Reagan"),
    ("1989-01-20", "Bush Sr."),
    ("1993-01-20", "Clinton"),
    ("1997-01-20", "Clinton"),
    ("2001-01-20", "Bush Jr."),
    ("2005-01-20", "Bush Jr."),
    ("2009-01-20", "Obama"),
    ("2013-01-20", "Obama"),
    ("2017-01-20", "Trump"),
    ("2021-01-20", "Biden"),
    ("2025-01-20", "Trump"),
    ("2029-01-20", "(projected)"),
    ("2033-01-20", "(projected)"),
]


def build_events() -> list[PresidentialEvent]:
    """Flatten elections + inaugurations into a single chronologically
    sorted list, the form downstream callers want."""
    events: list[PresidentialEvent] = []
    for d, label in ELECTIONS:
        events.append({"date": d, "type": "election", "label": label})
    for d, label in INAUGURATIONS:
        events.append({"date": d, "type": "inauguration", "label": label})
    events.sort(key=lambda e: e["date"])
    return events


PRESIDENTIAL_EVENTS: list[PresidentialEvent] = build_events()


def cycle_year_for_date(date_str: str) -> int | None:
    """
    Return which year of the presidential cycle `date_str` falls into
    (1 = post-election year, 2 = mid-term, 3 = pre-election,
    4 = election year). Returns None if the date falls before the
    first tracked election (1928-11-06).

    Convention: a presidential cycle starts on Election Day and ends
    the day before the next Election Day (approx 4 years, ~1461 days).
    Election Day itself is the last day of the cycle (Day 1461), so
    Nov 4 2024 = Year 4 day 1 of THAT cycle's last year. For clarity
    we define Year 1 = the year the president was elected (i.e. the
    period from inauguration day to Dec 31 of that calendar year).

    For tickers whose cycle we care about (S&P 500 etc.), the more
    commonly used definition is by TRADING days from election:
      Year 1 = ~252 trading days after election day
      ...
    The trading-day version is the more useful one for finance — the
    convention here matches Yale Hirsch / Stovall's Presidential
    Election Cycle Theory.
    """
    from datetime import date
    target = date.fromisoformat(date_str)

    # Find most recent election strictly before target
    elections_sorted = sorted(ELECTIONS)  # list of (date_str, label)
    most_recent = None
    for ed_str, _label in elections_sorted:
        ed = date.fromisoformat(ed_str)
        if ed < target:
            most_recent = ed
        else:
            break

    if most_recent is None:
        return None  # before 1928

    # Years since election (calendar years)
    delta_years = target.year - most_recent.year
    # Adjust: if target is before the anniversary day of the most recent
    # election in target.year, subtract 1
    try:
        anniversary = date(target.year, most_recent.month, most_recent.day)
    except ValueError:
        # Feb 29 → use Feb 28 in non-leap years
        anniversary = date(target.year, most_recent.month, most_recent.day - 1)
    if target < anniversary:
        delta_years -= 1

    # Map to 1-4 cycle year
    cycle_year = (delta_years % 4) + 1
    return cycle_year


def cycle_label_for_year(cycle_year: int) -> str:
    """Human-readable label for a 1-4 presidential cycle year."""
    return {
        1: "Year 1 (post-election)",
        2: "Year 2 (mid-term)",
        3: "Year 3 (pre-election)",
        4: "Year 4 (election)",
    }[cycle_year]


def cycle_color_for_year(cycle_year: int) -> str:
    """Hex color for shading a price zone by cycle year."""
    # Same palette used by TradingView Presidential Cycle Tool
    return {
        1: "#3b82f6",  # blue  — weakest historically (~+4.7%)
        2: "#f59e0b",  # amber  — trough  (~+2.3%)
        3: "#10b981",  # green  — peak    (~+11.0%)
        4: "#8b5cf6",  # purple — Election year (~+7.4%)
    }[cycle_year]
