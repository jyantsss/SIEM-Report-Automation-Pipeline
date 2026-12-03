import pandas as pd


def convert_epoch_columns(df, columns=None, utc_offset_hours=0):

    targets = set(columns or [])
    if "log_ts" in df.columns:
        targets.add("log_ts")

    for col in targets:
        if col not in df.columns:
            continue

        def _convert(value):
            try:
                number = float(value)
            except (TypeError, ValueError):
                return value
            if number < 1e9:      # too small to be an epoch - leave as is
                return value
            unit = "ms" if number > 1e12 else "s"
            dt = pd.to_datetime(number, unit=unit) + pd.Timedelta(hours=utc_offset_hours)
            return dt.strftime("%Y/%m/%d %H:%M:%S")

        df[col] = df[col].apply(_convert)

    return df


def extract_timechart(result, timestamp_field="timestamp", value_field="count()"):
    rows = result.get("rows", [])
    if not rows:
        return pd.DataFrame(columns=[timestamp_field, value_field])

    clean_rows = []
    for row in rows:
        ts = row.get(timestamp_field)
        children = row.get("children", [])
        value = children[0].get(value_field, 0) if children else 0
        clean_rows.append({timestamp_field: ts, value_field: value})

    # deliberately NOT sorted - must stay in chronological order for a line chart
    return pd.DataFrame(clean_rows)


def extract_table(result, fields=None, sort=True):
    rows = result.get("rows", [])
    if not rows:
        return pd.DataFrame(columns=fields or [])

    if fields is None:
        fields = [k for k in rows[0].keys() if not k.startswith("_")]

    clean_rows = [{k: row.get(k) for k in fields} for row in rows]
    df = pd.DataFrame(clean_rows)

    if sort:
        sort_col = df.columns[-1]
        df = df.sort_values(sort_col, ascending=False).reset_index(drop=True)

    return df