from datetime import datetime, timedelta
import pandas as pd


def parse_timestamp(value):
    try:
        numeric = float(value)
        if numeric > 1e12:
            return pd.to_datetime(numeric, unit="ms")
        else:
            return pd.to_datetime(numeric, unit="s")
    except (TypeError, ValueError):
        return pd.to_datetime(value)


def get_previous_month_tag():
    today = datetime.now()
    first_day_this_month = today.replace(day=1)
    last_day_prev_month = first_day_this_month - timedelta(days=1)
    return last_day_prev_month.strftime("%Y-%m")


def _apply_utc_offset_compensation(dt, utc_offset_hours):
    if not utc_offset_hours:
        return dt
    return dt - timedelta(hours=utc_offset_hours)


def build_time_range(start_date=None, end_date=None,
                      start_time="00:00:00", end_time="23:59:59",
                      utc_offset_hours=0):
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