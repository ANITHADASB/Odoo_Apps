# -*- coding: utf-8 -*-
"""Date filter utilities for ADB Dashboard Ninja."""

from datetime import timedelta

from odoo import fields
from odoo.tools import DEFAULT_SERVER_DATETIME_FORMAT

DATE_FILTER_SELECTION = [
    ('all', 'All Time'),
    ('today', 'Today'),
    ('yesterday', 'Yesterday'),
    ('tomorrow', 'Tomorrow'),
    ('this_week', 'This Week'),
    ('this_month', 'This Month'),
    ('this_quarter', 'This Quarter'),
    ('this_year', 'This Year'),
    ('week_to_date', 'Week to Date'),
    ('month_to_date', 'Month to Date'),
    ('quarter_to_date', 'Quarter to Date'),
    ('year_to_date', 'Year to Date'),
    ('last_7_days', 'Last 7 Days'),
    ('last_30_days', 'Last 30 Days'),
    ('last_90_days', 'Last 90 Days'),
    ('last_365_days', 'Last 365 Days'),
    ('last_week', 'Last Week'),
    ('last_month', 'Last Month'),
    ('last_quarter', 'Last Quarter'),
    ('last_year', 'Last Year'),
    ('next_7_days', 'Next 7 Days'),
    ('next_30_days', 'Next 30 Days'),
    ('next_week', 'Next Week'),
    ('next_month', 'Next Month'),
    ('next_quarter', 'Next Quarter'),
    ('next_year', 'Next Year'),
    ('past_till_now', 'Past Till Now'),
    ('past_excluding_today', 'Past Excluding Today'),
    ('future_from_now', 'Future From Now'),
    ('future_from_tomorrow', 'Future From Tomorrow'),
    ('custom', 'Custom Range'),
]

ITEM_DATE_FILTER_SELECTION = [
    ('board', 'Use Dashboard Filter'),
] + DATE_FILTER_SELECTION


def get_date_filter_label(selection):
    labels = dict(ITEM_DATE_FILTER_SELECTION)
    return labels.get(selection, selection or 'All Time')


def _start_of_day(dt):
    return dt.replace(hour=0, minute=0, second=0, microsecond=0)


def _end_of_day(dt):
    return dt.replace(hour=23, minute=59, second=59, microsecond=999999)


def _start_of_week(dt):
    return _start_of_day(dt - timedelta(days=dt.weekday()))


def _end_of_week(dt):
    return _end_of_day(_start_of_week(dt) + timedelta(days=6))


def _start_of_month(dt):
    return _start_of_day(dt.replace(day=1))


def _start_of_quarter(dt):
    quarter_month = ((dt.month - 1) // 3) * 3 + 1
    return _start_of_day(dt.replace(month=quarter_month, day=1))


def _start_of_year(dt):
    return _start_of_day(dt.replace(month=1, day=1))


def _end_of_month(dt):
    if dt.month == 12:
        next_month = dt.replace(year=dt.year + 1, month=1, day=1)
    else:
        next_month = dt.replace(month=dt.month + 1, day=1)
    return _end_of_day(next_month - timedelta(days=1))


def _end_of_quarter(dt):
    quarter_start = _start_of_quarter(dt)
    if quarter_start.month == 10:
        next_q = quarter_start.replace(year=quarter_start.year + 1, month=1, day=1)
    else:
        next_q = quarter_start.replace(month=quarter_start.month + 3, day=1)
    return _end_of_day(next_q - timedelta(days=1))


def _end_of_year(dt):
    return _end_of_day(dt.replace(month=12, day=31))


def _parse_custom_datetime(value, end_of_day=False):
    if not value:
        return None
    if isinstance(value, str):
        if len(value) == 10:
            value = '%s 00:00:00' % value
            dt = fields.Datetime.to_datetime(value)
            return _end_of_day(dt) if end_of_day else _start_of_day(dt)
        return fields.Datetime.to_datetime(value)
    return value


def get_date_range(env, selection, custom_start=None, custom_end=None):
    """Return (date_from, date_to) datetimes for the given filter selection."""
    today = fields.Datetime.context_timestamp(env.user, fields.Datetime.now())
    today = today.replace(tzinfo=None)
    start = end = None

    if selection in (None, 'board'):
        return None, None
    if selection == 'all':
        return None, None
    if selection == 'today':
        start, end = _start_of_day(today), _end_of_day(today)
    elif selection == 'yesterday':
        day = today - timedelta(days=1)
        start, end = _start_of_day(day), _end_of_day(day)
    elif selection == 'tomorrow':
        day = today + timedelta(days=1)
        start, end = _start_of_day(day), _end_of_day(day)
    elif selection == 'this_week':
        start, end = _start_of_week(today), _end_of_day(today)
    elif selection == 'this_month':
        start, end = _start_of_month(today), _end_of_day(today)
    elif selection == 'this_quarter':
        start, end = _start_of_quarter(today), _end_of_day(today)
    elif selection == 'this_year':
        start, end = _start_of_year(today), _end_of_day(today)
    elif selection == 'week_to_date':
        start, end = _start_of_week(today), _end_of_day(today)
    elif selection == 'month_to_date':
        start, end = _start_of_month(today), _end_of_day(today)
    elif selection == 'quarter_to_date':
        start, end = _start_of_quarter(today), _end_of_day(today)
    elif selection == 'year_to_date':
        start, end = _start_of_year(today), _end_of_day(today)
    elif selection == 'last_7_days':
        start, end = _start_of_day(today - timedelta(days=6)), _end_of_day(today)
    elif selection == 'last_30_days':
        start, end = _start_of_day(today - timedelta(days=29)), _end_of_day(today)
    elif selection == 'last_90_days':
        start, end = _start_of_day(today - timedelta(days=89)), _end_of_day(today)
    elif selection == 'last_365_days':
        start, end = _start_of_day(today - timedelta(days=364)), _end_of_day(today)
    elif selection == 'last_week':
        week_start = _start_of_week(today) - timedelta(days=7)
        start, end = week_start, _end_of_day(week_start + timedelta(days=6))
    elif selection == 'last_month':
        first_this = _start_of_month(today)
        last_prev = first_this - timedelta(days=1)
        start, end = _start_of_month(last_prev), _end_of_month(last_prev)
    elif selection == 'last_quarter':
        q_start = _start_of_quarter(today)
        prev_end = q_start - timedelta(days=1)
        start, end = _start_of_quarter(prev_end), _end_of_quarter(prev_end)
    elif selection == 'last_year':
        prev = today.replace(year=today.year - 1)
        start, end = _start_of_year(prev), _end_of_year(prev)
    elif selection == 'next_7_days':
        start, end = _start_of_day(today), _end_of_day(today + timedelta(days=6))
    elif selection == 'next_30_days':
        start, end = _start_of_day(today), _end_of_day(today + timedelta(days=29))
    elif selection == 'next_week':
        next_week_start = _start_of_week(today) + timedelta(days=7)
        start, end = next_week_start, _end_of_day(next_week_start + timedelta(days=6))
    elif selection == 'next_month':
        if today.month == 12:
            next_month_start = today.replace(year=today.year + 1, month=1, day=1)
        else:
            next_month_start = today.replace(month=today.month + 1, day=1)
        start, end = _start_of_month(next_month_start), _end_of_month(next_month_start)
    elif selection == 'next_quarter':
        q_start = _start_of_quarter(today)
        if q_start.month == 10:
            next_q_start = q_start.replace(year=q_start.year + 1, month=1, day=1)
        else:
            next_q_start = q_start.replace(month=q_start.month + 3, day=1)
        start, end = _start_of_quarter(next_q_start), _end_of_quarter(next_q_start)
    elif selection == 'next_year':
        next_year = today.replace(year=today.year + 1)
        start, end = _start_of_year(next_year), _end_of_year(next_year)
    elif selection == 'past_till_now':
        start, end = None, _end_of_day(today)
    elif selection == 'past_excluding_today':
        start, end = None, _end_of_day(today - timedelta(days=1))
    elif selection == 'future_from_now':
        start, end = _start_of_day(today), None
    elif selection == 'future_from_tomorrow':
        start, end = _start_of_day(today + timedelta(days=1)), None
    elif selection == 'custom':
        start = _parse_custom_datetime(custom_start, end_of_day=False)
        end = _parse_custom_datetime(custom_end, end_of_day=True)
    else:
        return None, None

    return start, end


def format_datetime(dt):
    if not dt:
        return False
    if isinstance(dt, str):
        return dt
    return dt.strftime(DEFAULT_SERVER_DATETIME_FORMAT)


def format_date_display(env, dt):
    if not dt:
        return ''
    if isinstance(dt, str):
        dt = fields.Datetime.to_datetime(dt)
    local_dt = fields.Datetime.context_timestamp(env.user, dt)
    return local_dt.strftime('%d %b %Y')
