import logging

logger = logging.getLogger(__name__)


def save_table_excel(df, out_path, sheet_name="Sheet1"):
    """Saves a pandas DataFrame as a real .xlsx file (not an image)."""
    if df.empty:
        logger.warning(f"Empty DataFrame - skipping Excel export for {out_path}")
        return
    df.to_excel(out_path, index=False, sheet_name=sheet_name)
    logger.info(f"Saved Excel file: {out_path}")