"""Thin retry wrapper around nba_api endpoint calls.
nba_api injects required headers, but stats.nba.com still rate-limits.
Retry on 429/5xx with exponential backoff.

Note: nba_api does not call raise_for_status(), so non-2xx responses do not
raise RequestException. Instead, a 429/5xx with an empty body causes
json.JSONDecodeError (subclass of ValueError) when the caller calls get_dict().
We catch ValueError as always-retryable for that reason."""
import time
from typing import Callable, TypeVar
from requests.exceptions import RequestException

SLEEP_BASE = 0.6

T = TypeVar("T")

def call_with_retry(fn: Callable[[], T], *, max_attempts: int = 4) -> T:
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except (RequestException, ValueError) as e:
            last_exc = e
            if isinstance(e, RequestException):
                status = getattr(getattr(e, "response", None), "status_code", None)
                if status not in (429, 500, 502, 503, 504) and attempt > 0:
                    raise
            time.sleep(SLEEP_BASE * (2 ** attempt))
    raise RuntimeError(f"call failed after {max_attempts} attempts") from last_exc
