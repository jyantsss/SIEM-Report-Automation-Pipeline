import os
import json
import time
import logging
import yaml
from datetime import datetime
from dotenv import load_dotenv

from src.logpoint_client import LogpointClient
from src.data_extractor import extract_table, extract_timechart
from src.renderer import render_table_image_paginated, render_line_chart
from src.excel_writer import save_table_excel
from src.date_utils import build_time_range, get_previous_month_tag, parse_timestamp

load_dotenv()   # reads .env file in project root, sets values as environment variables

logger = logging.getLogger(__name__)


def load_config(config_path):
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def setup_logging(client_name, month_tag, logs_dir):
    os.makedirs(logs_dir, exist_ok=True)
    log_file = os.path.join(logs_dir, f"{client_name}_{month_tag}.log")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[
            logging.FileHandler(log_file),
            logging.StreamHandler(),  # also print to console
        ],
    )


def log_daily_and_total_counts(df, title, timestamp_field="timestamp", value_field="count()"):
    """
    Given a timechart DataFrame (timestamp + count() per bucket), logs
    the total log count for the whole period to the console/log file.
    """
    if df.empty:
        logger.warning(f"No data to summarize for '{title}'")
        return

    parsed_dates = df[timestamp_field].apply(parse_timestamp)
    daily = df.groupby(parsed_dates.dt.date)[value_field].sum()

    total_count = int(daily.sum())
    logger.info(f"{title}: total logs for the period: {total_count:,}")


def run_client_report(config_path, output_root="output", logs_root="logs"):
    cfg = load_config(config_path)

    client_name = cfg["client_name"].replace(" ", "_")
    month_tag = get_previous_month_tag()   # e.g. "2026-07" - the period the report covers

    setup_logging(client_name, month_tag, logs_root)
    logger.info(f"=== Starting report run for {client_name} ({month_tag}) ===")

    lp_cfg = cfg["logpoint"]

    secret_key_env_name = lp_cfg["secret_key_env"]
    secret_key = os.environ.get(secret_key_env_name)
    if not secret_key:
        raise EnvironmentError(
            f"Environment variable '{secret_key_env_name}' is not set. "
            f"Add it to your .env file (see .env.example)."
        )

    client = LogpointClient(
        host=lp_cfg["host"],
        username=lp_cfg["username"],
        secret_key=secret_key,
        verify_ssl=lp_cfg.get("verify_ssl", False),
    )
    default_repos = lp_cfg["repos"]

    defaults = cfg.get("defaults", {})
    delay_between_queries = defaults.get("delay_between_queries", 3)

    # Priority order for time_range:
    #   1. defaults.time_range - explicit full override (e.g. "Last 7 days")
    #   2. defaults.start_date + end_date - explicit dates, auto time boundary
    #   3. nothing set - automatic full previous calendar month
    # start_time/end_time apply in cases 2 and 3, letting a client override
    # just the time boundary (e.g. a 12-hour shift cutoff).
    # utc_offset_hours compensates for Logpoint's API interpreting date
    # strings as UTC (confirmed by comparing UI vs script results) - set
    # to the client's real UTC offset (e.g. 5.75 for Nepal) if needed.
    default_time_range = defaults.get("time_range") or build_time_range(
        start_date=defaults.get("start_date"),
        end_date=defaults.get("end_date"),
        start_time=defaults.get("start_time", "00:00:00"),
        end_time=defaults.get("end_time", "23:59:59"),
        utc_offset_hours=defaults.get("utc_offset_hours", 0),
    )
    logger.info(f"Using time_range: {default_time_range}")

    # Set up output folders for this client/month
    base_dir = os.path.join(output_root, client_name, month_tag)
    raw_dir = os.path.join(base_dir, "raw")
    images_dir = os.path.join(base_dir, "images")
    excel_dir = os.path.join(base_dir, "excel")
    os.makedirs(raw_dir, exist_ok=True)
    os.makedirs(images_dir, exist_ok=True)
    os.makedirs(excel_dir, exist_ok=True)

    report_items = cfg["report_items"]
    total = len(report_items)
    results_summary = []

    for idx, item in enumerate(report_items, start=1):
        tag = item["tag"]
        title = item.get("title", tag)
        logger.info(f"[{idx}/{total}] Running query '{tag}' - {title}")

        try:
            query_repos = item.get("repos", default_repos)

            result = client.run_search(
                query=item["query"],
                time_range=item.get("time_range", default_time_range),
                repos=query_repos,
                limit=item.get("limit", defaults.get("limit", 100)),
                poll_interval=defaults.get("poll_interval", 2),
                max_wait=item.get("max_wait", defaults.get("max_wait", 120)),
            )

            is_partial = bool(result.get("partial"))
            if is_partial:
                logger.warning(
                    f"[{idx}/{total}] '{tag}' timed out - using PARTIAL results "
                    f"(counts will be lower than the true totals)"
                )

            # Save raw JSON for audit / re-render without re-querying
            raw_path = os.path.join(raw_dir, f"{tag}.json")
            with open(raw_path, "w") as f:
                json.dump(result, f, indent=2)

            # Extract + render
            viz = item.get("viz", "table")
            image_path = os.path.join(images_dir, f"{tag}.png")

            if viz == "line_chart":
                # timechart rows are nested (count() is inside a "children"
                # list per row), so use the dedicated timechart extractor
                df = extract_timechart(result)
                render_line_chart(df, image_path, title=title)
                log_daily_and_total_counts(df, title)
            elif viz == "excel":
                df = extract_table(result, fields=item.get("fields"))
                excel_path = os.path.join(excel_dir, f"{tag}.xlsx")
                save_table_excel(df, excel_path)
            else:
                df = extract_table(result, fields=item.get("fields"))
                render_table_image_paginated(
                    df, image_path, title=title, max_rows=10,
                    max_total_rows=item.get("max_rows", defaults.get("max_rows", 60)),
                )

            if is_partial:
                results_summary.append((tag, "PARTIAL", "timed out - partial results saved"))
                logger.info(f"[{idx}/{total}] '{tag}' saved with PARTIAL results.")
            else:
                results_summary.append((tag, "SUCCESS", None))
                logger.info(f"[{idx}/{total}] '{tag}' completed successfully.")

        except Exception as e:
            logger.error(f"[{idx}/{total}] '{tag}' FAILED: {e}")
            results_summary.append((tag, "FAILED", str(e)))

        # Deliberate pause between queries to keep load low on the client's
        # Logpoint instance, even though each call above already blocks
        # until that query is fully done.
        if idx < total:
            time.sleep(delay_between_queries)

    # Final summary
    logger.info("=== Run summary ===")
    for tag, status, error in results_summary:
        if status == "SUCCESS":
            logger.info(f"  {tag}: SUCCESS")
        elif status == "PARTIAL":
            logger.warning(f"  {tag}: PARTIAL - {error}")
        else:
            logger.warning(f"  {tag}: FAILED - {error}")

    success_count = sum(1 for _, status, _ in results_summary if status == "SUCCESS")
    partial_count = sum(1 for _, status, _ in results_summary if status == "PARTIAL")
    logger.info(
        f"Completed {success_count}/{total} queries fully, "
        f"{partial_count} partial (timed out)."
    )
    logger.info(f"Images saved to: {images_dir}")
    logger.info(f"Excel files saved to: {excel_dir}")
    logger.info(f"Raw JSON saved to: {raw_dir}")

    return results_summary