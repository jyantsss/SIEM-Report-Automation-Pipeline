import matplotlib
matplotlib.use("Agg")  # no GUI needed, just save to file
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter
import numpy as np
from scipy.interpolate import make_interp_spline
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def render_table_image(df, out_path, title=""):
    """
    Renders a pandas DataFrame to a clean PNG table image using pure
    matplotlib - no browser/Chrome dependency (unlike dataframe_image),
    so this packages correctly into a standalone .exe via PyInstaller.
    """
    if df.empty:
        logger.warning(f"Empty DataFrame - skipping image render for {out_path}")
        return

    n_rows, n_cols = df.shape
    fig_width = max(6, n_cols * 2.2)
    fig_height = max(1.5, 0.5 + n_rows * 0.4)

    fig, ax = plt.subplots(figsize=(fig_width, fig_height))
    ax.axis("off")

    if title:
        ax.set_title(title, fontsize=12, fontweight="bold", pad=12)

    table = ax.table(
        cellText=df.values,
        colLabels=df.columns,
        cellLoc="center",
        loc="center",
    )
    table.auto_set_font_size(False)
    table.set_fontsize(10)
    table.scale(1, 1.6)

    # Style header row and alternate row shading, similar to a typical
    # report table look
    for (row, col), cell in table.get_celld().items():
        if row == 0:
            cell.set_facecolor("#4B2E83")
            cell.set_text_props(color="white", weight="bold")
        elif row % 2 == 0:
            cell.set_facecolor("#f2f2f2")

    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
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


def _human_format_y(value, pos):
    """Formats y-axis ticks as 3M / 1.5K / 250 instead of scientific notation."""
    abs_value = abs(value)
    if abs_value >= 1_000_000:
        formatted = f"{value / 1_000_000:.1f}M"
    elif abs_value >= 1_000:
        formatted = f"{value / 1_000:.1f}K"
    else:
        return f"{value:.0f}"
    return formatted.replace(".0M", "M").replace(".0K", "K")


def render_line_chart(df, out_path, title="", x_field=None, y_field=None):
    """
    Renders a time series DataFrame as a smoothed line chart PNG, styled
    to match Logpoint's timechart look: purple curve, markers at actual
    data points, K/M-formatted y-axis, and date-aware x-axis labels.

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

    x_dates = df[x_field].apply(_parse_timestamp)
    y_values = df[y_field].fillna(0).astype(float).values
    x_num = mdates.date2num(x_dates)

    # drop any points where the timestamp itself failed to parse (NaT)
    valid = ~pd.isna(x_num)
    x_num = x_num[valid]
    y_values = y_values[valid]

    if len(x_num) == 0:
        logger.warning(f"No valid data points after cleaning - skipping chart render for {out_path}")
        return

    fig, ax = plt.subplots(figsize=(12, 5))

    # Smooth curve via spline interpolation (needs at least 4 points).
    # The underlying data points don't change - this only smooths the
    # line drawn BETWEEN them, same as Logpoint's chart rendering.
    if len(x_num) >= 4:
        x_smooth = np.linspace(x_num.min(), x_num.max(), 300)
        spline = make_interp_spline(x_num, y_values, k=3)
        y_smooth = spline(x_smooth)
        ax.plot(x_smooth, y_smooth, color="#4B2E83", linewidth=1.5)
    else:
        ax.plot(x_num, y_values, color="#4B2E83", linewidth=1.5)

    # Actual data points plotted separately as markers on top of the curve
    ax.plot(x_num, y_values, linestyle="None", marker="o",
            color="#4B2E83", markersize=4)

    ax.set_title(title)
    ax.grid(True, alpha=0.3)
    ax.set_xlim(x_num.min(), x_num.max())

    # Date-aware x-axis: automatically picks sensible labels (dates for
    # wide ranges, times for narrow ranges) instead of a fixed format
    # that repeats "00:00:00" across a multi-day range.
    locator = mdates.AutoDateLocator()
    ax.xaxis.set_major_locator(locator)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))

    # K/M-formatted y-axis instead of scientific notation
    ax.yaxis.set_major_formatter(FuncFormatter(_human_format_y))

    fig.autofmt_xdate()
    plt.tight_layout()
    plt.savefig(out_path, dpi=150)
    plt.close(fig)
    logger.info(f"Saved line chart image: {out_path}")