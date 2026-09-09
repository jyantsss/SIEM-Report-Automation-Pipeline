from datetime import datetime, timedelta
import pandas as pd


def parse_timestamp(value):
    """
    Parses a single timestamp value that could be:
    - an epoch number in seconds (e.g. 1783209600)
    - an epoch number in milliseconds (e.g. 1783209600000)
    - an already-formatted date string (e.g. "2026/08/03 06:28:48")
    Logpoint can mix these within the same result set, so each value is
    checked individually rather than assuming the whole column matches
    one format.
    """
    try:
        numeric = float(value)
        if numeric > 1e12:
            return pd.to_datetime(numeric, unit="ms")
        else:
            return pd.to_datetime(numeric, unit="s")
    except (TypeError, ValueError):
        return pd.to_datetime(value)


def get_previous_month_tag():
    """
    Returns the previous month as 'YYYY-MM', for naming output folders
    and log files after the period the report actually covers (not the
    date the script happens to be run on).
    """
    today = datetime.now()
    first_day_this_month = today.replace(day=1)
    last_day_prev_month = first_day_this_month - timedelta(days=1)
    return last_day_prev_month.strftime("%Y-%m")


def _apply_utc_offset_compensation(dt, utc_offset_hours):
    """
    Logpoint's search API interprets the date/time string you send as UTC,
    with no timezone context - but the Logpoint web UI converts your
    browser's local time to the correct UTC instant before sending its
    request. Sending a plain local time string (e.g. "2026/08/01 00:00:00"
    meant as Nepal time, UTC+5:45) gets misread as UTC directly, landing
    5h45m later than intended.

    To compensate: shift the intended local datetime backward by the
    client's UTC offset before formatting it into the request string, so
    that when Logpoint reads it "as UTC", it lands on the correct real
    moment - matching what the UI would have sent for the same local time.

    utc_offset_hours: the client's UTC offset (e.g. 5.75 for Nepal/UTC+5:45).
    Use 0 (default) for clients where this compensation isn't needed, e.g.
    if their Logpoint instance is already configured to interpret times in
    local timezone, or is UTC itself.
    """
    if not utc_offset_hours:
        return dt
    return dt - timedelta(hours=utc_offset_hours)


def build_time_range(start_date=None, end_date=None,
                      start_time="00:00:00", end_time="23:59:59",
                      utc_offset_hours=0):
    """
    Builds a Logpoint-formatted time_range string.

    If start_date AND end_date are both given (format: "YYYY/MM/DD"), uses
    those exact dates. If either is missing, automatically falls back to
    the full previous calendar month instead.

    start_time / end_time apply either way - they control just the time
    boundary, whether the dates are manual or automatic.

    utc_offset_hours: see _apply_utc_offset_compensation() - set this to
    the client's real UTC offset if their Logpoint API is misreading local
    time strings as UTC (confirmed by comparing UI vs API results).
    """
    if start_date and end_date:
        start_dt = datetime.strptime(f"{start_date} {start_time}", "%Y/%m/%d %H:%M:%S")
        end_dt = datetime.strptime(f"{end_date} {end_time}", "%Y/%m/%d %H:%M:%S")

        start_dt = _apply_utc_offset_compensation(start_dt, utc_offset_hours)
        end_dt = _apply_utc_offset_compensation(end_dt, utc_offset_hours)

        return f"{start_dt.strftime('%Y/%m/%d %H:%M:%S')} To {end_dt.strftime('%Y/%m/%d %H:%M:%S')}"

    return get_previous_month_range(start_time=start_time, end_time=end_time,
                                     utc_offset_hours=utc_offset_hours)


def get_previous_month_range(start_time="00:00:00", end_time="23:59:59",
                              utc_offset_hours=0):
    """
    Returns a Logpoint-formatted time_range string covering the FULL
    previous calendar month, relative to whatever day this is run on.

    start_time / end_time: the TIME portion only (HH:MM:SS), used on the
    first and last day of the previous month. Dates are always computed
    automatically - only the time boundaries are configurable, since some
    clients' Logpoint instances use a non-midnight day boundary (e.g. a
    12-hour shift cutoff instead of 00:00-23:59:59).

    utc_offset_hours: see _apply_utc_offset_compensation() - set this to
    the client's real UTC offset if their Logpoint API is misreading local
    time strings as UTC.

    Example: if run any day in August 2026 with defaults, returns:
    "2026/07/01 00:00:00 To 2026/07/31 23:59:59"

    This works correctly across month/year boundaries (e.g. running in
    January correctly returns December of the previous year).
    """
    today = datetime.now()

    first_day_this_month = today.replace(day=1)
    last_day_prev_month = first_day_this_month - timedelta(days=1)
    first_day_prev_month = last_day_prev_month.replace(day=1)

    start_dt = datetime.strptime(
        first_day_prev_month.strftime(f"%Y/%m/%d {start_time}"), "%Y/%m/%d %H:%M:%S"
    )
    end_dt = datetime.strptime(
        last_day_prev_month.strftime(f"%Y/%m/%d {end_time}"), "%Y/%m/%d %H:%M:%S"
    )

    start_dt = _apply_utc_offset_compensation(start_dt, utc_offset_hours)
    end_dt = _apply_utc_offset_compensation(end_dt, utc_offset_hours)

    return f"{start_dt.strftime('%Y/%m/%d %H:%M:%S')} To {end_dt.strftime('%Y/%m/%d %H:%M:%S')}"