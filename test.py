import requests
import json
import time
import urllib3
import pandas as pd
import dataframe_image as dfi



def run_search(host, username, secret_key, query, time_range, repos,
                limit=100, poll_interval=2, max_wait=60):
    """
    Submits a query to Logpoint's /getsearchlogs endpoint and polls the
    SAME endpoint (with just search_id) until final=True is returned.
    """
    url = f"{host}/getsearchlogs"
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    # --- Step 1: submit query, get search_id back ---
    submit_payload = {
        "username": username,
        "secret_key": secret_key,
        "requestData": json.dumps({
            "query": query,
            "time_range": time_range,
            "limit": limit,
            "repos": repos,
        }),
    }
    r = requests.post(url, headers=headers, data=submit_payload, verify=False)
    r.raise_for_status()
    submit_data = r.json()
    search_id = submit_data["search_id"]
    print("search_id:", search_id)

    # --- Step 2: poll same endpoint with just search_id ---
    elapsed = 0
    while elapsed < max_wait:
        poll_payload = {
            "username": username,
            "secret_key": secret_key,
            "requestData": json.dumps({"search_id": search_id}),
        }
        res = requests.post(url, headers=headers, data=poll_payload, verify=False)
        res.raise_for_status()
        data = res.json()

        if data.get("final"):
            return data

        time.sleep(poll_interval)
        elapsed += poll_interval

    raise TimeoutError(f"Search {search_id} did not finish in {max_wait}s")


def extract_table(result, fields):
    """
    Pulls only the fields you care about out of the raw Logpoint rows
    (drops internal metadata like _type_str, _group, etc.).

    fields: tuple of raw field names to keep, e.g. ("device_ip", "count()")
    """
    rows = result["rows"]
    clean_rows = [{k: row.get(k) for k in fields} for row in rows]
    df = pd.DataFrame(clean_rows)

    # sort by the last column (usually the count/metric) descending
    sort_col = df.columns[-1]
    df = df.sort_values(sort_col, ascending=False).reset_index(drop=True)
    return df


def render_table_image(df, out_path):
    """Renders a pandas DataFrame to a clean PNG table image."""
    styled = df.style.hide(axis="index")
    dfi.export(styled, out_path)
    print(f"Table image saved to: {out_path}")


if __name__ == "__main__":
    HOST = "https://192.168.119.199"
    USERNAME = "thakurj"
    SECRET_KEY = "dc7b602dd9281e92c6bc606c1b8bd606"

    QUERY = "|chart count() by device_ip"
    TIME_RANGE = "Last 24 hours"
    REPOS = [
        "127.0.0.1:5504/Firewall",
        "127.0.0.1:5504/HaProxy",
        "127.0.0.1:5504/Linux",
        "127.0.0.1:5504/Security_Devices",
        "127.0.0.1:5504/Windows",
        "127.0.0.1:5504/_LogPointAlerts",
        "127.0.0.1:5504/_logpoint",
        "127.0.0.1:5504/default",
    ]

    # --- Run the query ---
    result = run_search(
        host=HOST,
        username=USERNAME,
        secret_key=SECRET_KEY,
        query=QUERY,
        time_range=TIME_RANGE,
        repos=REPOS,
        limit=7,
    )

    # --- Extract just device_ip and count() ---
    df = extract_table(
        result,
        fields=("device_ip", "count()"),
    )
    print("\nExtracted table:")
    print(df)

    # --- Render as image ---
    render_table_image(df, "top_devices_table.png")