from __future__ import annotations

import calendar
from dataclasses import dataclass
from datetime import date

from sqlalchemy import and_

from app.core.enums import ComparisonModeEnum


@dataclass(frozen=True)
class ResolvedDateWindow:
    start: date
    end: date


def resolve_selected_window(
    *,
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
    exact_date: date | None = None,
) -> ResolvedDateWindow | None:
    if exact_date is not None:
        return ResolvedDateWindow(start=exact_date, end=exact_date)

    if month is not None and year is None:
        raise ValueError("Month filtering requires a year.")

    if day is not None and (year is None or month is None):
        raise ValueError("Day filtering requires both year and month.")

    if year is None:
        return None

    if month is None:
        return ResolvedDateWindow(start=date(year, 1, 1), end=date(year, 12, 31))

    if day is None:
        last_day = calendar.monthrange(year, month)[1]
        return ResolvedDateWindow(start=date(year, month, 1), end=date(year, month, last_day))

    selected = date(year, month, day)
    return ResolvedDateWindow(start=selected, end=selected)


def build_date_clause(
    column,
    *,
    comparison_mode: ComparisonModeEnum,
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
    exact_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
):
    if comparison_mode == ComparisonModeEnum.BETWEEN:
        if start_date is None or end_date is None:
            raise ValueError("Start date and end date are required for range mode.")
        if end_date < start_date:
            raise ValueError("End date cannot be earlier than start date.")
        return and_(column.is_not(None), column >= start_date, column <= end_date)

    window = resolve_selected_window(year=year, month=month, day=day, exact_date=exact_date)
    if window is None:
        return None

    if comparison_mode == ComparisonModeEnum.BEFORE:
        return and_(column.is_not(None), column < window.start)

    if comparison_mode == ComparisonModeEnum.AFTER:
        return and_(column.is_not(None), column > window.end)

    return and_(column.is_not(None), column >= window.start, column <= window.end)


def matches_date_filter(
    target_date: date | None,
    *,
    comparison_mode: ComparisonModeEnum,
    year: int | None = None,
    month: int | None = None,
    day: int | None = None,
    exact_date: date | None = None,
    start_date: date | None = None,
    end_date: date | None = None,
) -> bool:
    if target_date is None:
        return False

    if comparison_mode == ComparisonModeEnum.BETWEEN:
        if start_date is None or end_date is None:
            raise ValueError("Range mode requires both start_date and end_date.")
        return start_date <= target_date <= end_date

    window = resolve_selected_window(year=year, month=month, day=day, exact_date=exact_date)
    if window is None:
        return True

    if comparison_mode == ComparisonModeEnum.BEFORE:
        return target_date < window.start

    if comparison_mode == ComparisonModeEnum.AFTER:
        return target_date > window.end

    return window.start <= target_date <= window.end

