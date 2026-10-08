import requests
import json
import time
import logging
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

logger = logging.getLogger(__name__)


class LogpointClient:
    """
    Wraps the Logpoint search flow confirmed working against this instance:
    a single /getsearchlogs endpoint used both to submit a query (returns
    a search_id) and to poll for results (send back the search_id, repeat
    until the response has final=True).
    """

    def __init__(self, host, username, secret_key, verify_ssl=False):
        self.host = host.rstrip("/")
        self.username = username
        self.secret_key = secret_key
        self.verify_ssl = verify_ssl
        self.url = f"{self.host}/getsearchlogs"
        self.headers = {"Content-Type": "application/x-www-form-urlencoded"}

    def _post(self, request_data):
        payload = {
            "username": self.username,
            "secret_key": self.secret_key,
            "requestData": json.dumps(request_data),
        }
        response = requests.post(
            self.url, headers=self.headers, data=payload, verify=self.verify_ssl
        )
        response.raise_for_status()
        return response.json()

    def run_search(self, query, time_range, repos, max_wait, limit=100,
                    poll_interval=2):
        """
        Submits a query and polls until complete. Returns the final
        response dict (contains 'rows', 'columns', etc.).

        If max_wait seconds pass before Logpoint marks the search final,
        this returns the most recent (partial) response instead of
        raising, with result["partial"] = True so callers can flag it.
        Partial counts are lower than the true totals, since Logpoint
        is still aggregating when we stop asking.
        """
        submit_data = self._post({
            "query": query,
            "time_range": time_range,
            "limit": limit,
            "repos": repos,
        })

        search_id = submit_data["search_id"]
        logger.info(f"Submitted search_id={search_id} for query: {query}")

        start = time.monotonic()
        last_result = None

        while True:
            poll_result = self._post({"search_id": search_id})
            last_result = poll_result
            elapsed = int(time.monotonic() - start)

            if poll_result.get("final"):
                logger.info(f"search_id={search_id} completed in ~{elapsed}s")
                poll_result["partial"] = False
                return poll_result

            if elapsed >= max_wait:
                break

            time.sleep(poll_interval)

        logger.warning(
            f"search_id={search_id} not final after {max_wait}s - "
            f"returning partial result collected so far"
        )
        last_result["partial"] = True
        return last_result