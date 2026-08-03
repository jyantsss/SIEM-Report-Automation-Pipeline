import pandas as pd


def extract_timechart(result, timestamp_field="timestamp", value_field="count()"):
    """
    Timechart responses have a different (nested) row shape than normal
    chart queries - the metric isn't a top-level field, it's inside a
    'children' list per row, e.g.:

    {
      "timestamp": "2026/08/03 06:28:48",
      "children": [ { "count()": 783, ... } ]
    }

    This flattens that into a simple two-column DataFrame:
    timestamp | count()
    """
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
    """
    Pulls the requested fields out of raw Logpoint rows, dropping
    internal metadata fields (_type_str, _group, etc.).

    fields: list/tuple of raw field names to keep, e.g. ["device_ip", "count()"]
            If None, auto-detects by keeping every field that does NOT
            start with "_" (Logpoint's internal metadata fields all do).
            Useful for queries like timechart where the exact field name
            isn't known ahead of time.
    sort:   If True (default), sorts by the last column descending -
            correct for "top N" style tables. Set to False for time
            series data (e.g. timechart) where rows must stay in
            chronological order instead of being reordered by value.
    """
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