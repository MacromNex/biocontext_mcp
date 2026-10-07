"""
Shared API utilities for MCP scripts.

Common patterns for HTTP requests, error handling, and response processing.
Each function is self-contained and can be copied into individual scripts if needed.
"""

import requests
import time
from typing import Dict, Any, Optional, Union
import json


def make_api_request(
    url: str,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: int = 30,
    method: str = "GET"
) -> Dict[str, Any]:
    """
    Make an API request with standardized error handling.

    Args:
        url: Request URL
        params: Request parameters
        headers: Request headers
        timeout: Request timeout in seconds
        method: HTTP method

    Returns:
        Dict containing either response data or error information
    """
    try:
        response = requests.request(
            method=method.upper(),
            url=url,
            params=params,
            headers=headers,
            timeout=timeout
        )
        response.raise_for_status()

        # Try to parse as JSON, fall back to text
        try:
            return {"data": response.json(), "status": "success"}
        except json.JSONDecodeError:
            return {"data": response.text, "status": "success"}

    except requests.exceptions.Timeout:
        return {"error": f"Request timed out after {timeout} seconds", "status": "timeout"}
    except requests.exceptions.ConnectionError:
        return {"error": "Connection error", "status": "connection_error"}
    except requests.exceptions.HTTPError as e:
        return {"error": f"HTTP error: {e}", "status": "http_error", "status_code": e.response.status_code}
    except Exception as e:
        return {"error": f"Unexpected error: {e}", "status": "exception"}


def safe_api_call_with_retry(
    func,
    max_retries: int = 2,
    delay: float = 1.0,
    backoff: float = 1.5,
    *args,
    **kwargs
) -> Dict[str, Any]:
    """
    Call API function with retry logic and error handling.

    This is the reference implementation of the retry policy used by the
    runtime scripts. Those scripts are deliberately self-contained (see
    scripts/lib/README.md), so each one carries an inlined copy called
    ``_get_with_retry()`` that retries connection errors, HTTP 429 and
    HTTP 5xx with the same backoff. Keep the two in sync if you change this.

    Args:
        func: Function to call
        max_retries: Maximum number of retries
        delay: Delay before the first retry, in seconds
        backoff: Multiplier applied to the delay after each retry
        *args: Function arguments
        **kwargs: Function keyword arguments

    Returns:
        Dict with status and data/error information
    """
    wait = delay
    for attempt in range(max_retries + 1):
        try:
            result = func(*args, **kwargs)

            # If result has error, it's an API error (not an exception)
            if isinstance(result, dict) and "error" in result:
                if attempt < max_retries:
                    time.sleep(wait)
                    wait *= backoff
                    continue
                return {"status": "api_error", "error": result["error"], "data": None}

            return {"status": "success", "error": None, "data": result}

        except Exception as e:
            if attempt < max_retries:
                time.sleep(wait)
                wait *= backoff
                continue
            return {"status": "exception", "error": str(e), "data": None}

    return {"status": "max_retries_exceeded", "error": f"Failed after {max_retries + 1} attempts", "data": None}


def build_query_params(
    base_params: Dict[str, Any],
    additional_params: Optional[Dict[str, Any]] = None,
    filter_none: bool = True
) -> Dict[str, Any]:
    """
    Build query parameters, optionally filtering None values.

    Args:
        base_params: Base parameters
        additional_params: Additional parameters to merge
        filter_none: Filter out None values

    Returns:
        Combined and filtered parameters
    """
    params = base_params.copy()

    if additional_params:
        params.update(additional_params)

    if filter_none:
        params = {k: v for k, v in params.items() if v is not None}

    return params


def format_api_url(base_url: str, *path_segments) -> str:
    """
    Build API URL from base URL and path segments.

    Args:
        base_url: Base URL
        *path_segments: Path segments to append

    Returns:
        Complete URL
    """
    url = base_url.rstrip('/')

    for segment in path_segments:
        if segment:
            url = f"{url}/{str(segment).lstrip('/')}"

    return url


def extract_api_error_message(response_data: Any) -> str:
    """
    Extract error message from API response data.

    Args:
        response_data: API response data

    Returns:
        Error message string
    """
    if isinstance(response_data, dict):
        # Common error message fields
        error_fields = ['error', 'message', 'errorMessage', 'error_description', 'detail']

        for field in error_fields:
            if field in response_data:
                error_value = response_data[field]
                if isinstance(error_value, str):
                    return error_value
                elif isinstance(error_value, dict) and 'message' in error_value:
                    return error_value['message']

        # If no standard error field, return JSON representation
        return json.dumps(response_data)

    return str(response_data)


def validate_api_response(
    response_data: Any,
    required_fields: Optional[list] = None,
    expected_type: Optional[type] = None
) -> Dict[str, Any]:
    """
    Validate API response structure.

    Args:
        response_data: Response data to validate
        required_fields: List of required field names
        expected_type: Expected data type

    Returns:
        Validation result with status and error info
    """
    if expected_type and not isinstance(response_data, expected_type):
        return {
            "valid": False,
            "error": f"Expected {expected_type.__name__}, got {type(response_data).__name__}"
        }

    if required_fields and isinstance(response_data, dict):
        missing_fields = [field for field in required_fields if field not in response_data]
        if missing_fields:
            return {
                "valid": False,
                "error": f"Missing required fields: {missing_fields}"
            }

    return {"valid": True, "error": None}


class RateLimiter:
    """Simple rate limiter for API calls."""

    def __init__(self, calls_per_second: float = 10):
        self.calls_per_second = calls_per_second
        self.min_interval = 1.0 / calls_per_second
        self.last_call = 0

    def wait(self):
        """Wait if necessary to respect rate limit."""
        now = time.time()
        time_since_last = now - self.last_call

        if time_since_last < self.min_interval:
            sleep_time = self.min_interval - time_since_last
            time.sleep(sleep_time)

        self.last_call = time.time()