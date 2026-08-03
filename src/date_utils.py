from datetime import datetime, timedelta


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


def get_previous_month_range():
    """
    Returns a Logpoint-formatted time_range string covering the FULL
    previous calendar month, relative to whatever day this is run on.

    Example: if run any day in August 2026, returns:
    "2026/07/01 00:00:00 To 2026/07/31 23:59:59"

    This works correctly across month/year boundaries (e.g. running in
    January correctly returns December of the previous year).
    """
    today = datetime.now()

    first_day_this_month = today.replace(day=1)
    last_day_prev_month = first_day_this_month - timedelta(days=1)
    first_day_prev_month = last_day_prev_month.replace(day=1)

    start_str = first_day_prev_month.strftime("%Y/%m/%d 00:00:00")
    end_str = last_day_prev_month.strftime("%Y/%m/%d 23:59:59")

    return f"{start_str} To {end_str}"