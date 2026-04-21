from datetime import date

import pytest

from app.core.enums import ComparisonModeEnum
from app.services.date_filters import matches_date_filter, resolve_selected_window


def test_resolve_year_month_window():
    window = resolve_selected_window(year=2024, month=1)
    assert window is not None
    assert window.start == date(2024, 1, 1)
    assert window.end == date(2024, 1, 31)


def test_before_filter_uses_period_start():
    assert matches_date_filter(
        date(2023, 12, 31),
        comparison_mode=ComparisonModeEnum.BEFORE,
        year=2024,
        month=1,
    )
    assert not matches_date_filter(
        date(2024, 1, 1),
        comparison_mode=ComparisonModeEnum.BEFORE,
        year=2024,
        month=1,
    )


def test_on_filter_covers_full_month():
    assert matches_date_filter(
        date(2024, 1, 12),
        comparison_mode=ComparisonModeEnum.ON,
        year=2024,
        month=1,
    )
    assert not matches_date_filter(
        date(2024, 2, 1),
        comparison_mode=ComparisonModeEnum.ON,
        year=2024,
        month=1,
    )


def test_between_filter_is_inclusive():
    assert matches_date_filter(
        date(2023, 12, 31),
        comparison_mode=ComparisonModeEnum.BETWEEN,
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
    )


def test_month_without_year_is_rejected():
    with pytest.raises(ValueError):
        resolve_selected_window(month=2)

