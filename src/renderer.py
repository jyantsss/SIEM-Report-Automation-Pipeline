import dataframe_image as dfi
import matplotlib
matplotlib.use("Agg")  # no GUI needed, just save to file
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def render_table_image(df, out_path):
    """Renders a pandas DataFrame to a clean PNG table image."""
    if df.empty:
        logger.warning(f"Empty DataFrame - skipping image render for {out_path}")
        return
    styled = df.style.hide(axis="index")
    dfi.export(styled, out_path)
    logger.info(f"Saved table image: {out_path}")


def _parse_timestamp(value):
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


def render_line_chart(df, out_path, title="", x_field=None, y_field=None):
    """
    Renders a time series DataFrame as a line chart PNG (matches the
    Logpoint timechart style: purple line, markers, time on x-axis).

    x_field: column to use for the x-axis (timestamps). Defaults to the
             first column if not given.
    y_field: column to use for the y-axis (values). Defaults to the last
             column if not given.
    """
    if df.empty:
        logger.warning(f"Empty DataFrame - skipping chart render for {out_path}")
        return

    x_field = x_field or df.columns[0]
    y_field = y_field or df.columns[-1]

    x = df[x_field].apply(_parse_timestamp)

    fig, ax = plt.subplots(figsize=(12, 5))
    ax.plot(x, df[y_field], marker="o", color="#4B2E83",
            linewidth=1.5, markersize=4)

    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M:%S"))
    fig.autofmt_xdate()

    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)
    logger.info(f"Saved line chart image: {out_path}")