"""Search backends for PhoNumSpy.

One interface, three providers, chosen by whichever credentials exist:

    Brave Search API   BRAVE_API_KEY        ($5 monthly credit, card required)
    Google CSE         GOOGLE_API_KEY + GOOGLE_CSE_ID         (free 100 queries/day)
    DuckDuckGo         no credentials at all                  (no quota, throttled)

Default order is Brave, Google, DuckDuckGo: the first backend that is configured
and answers is used. Override with the environment variable

    PHONUMSPY_ENGINE=brave|google|ddg|auto          (default: auto)
    PHONUMSPY_ENGINE=ddg,brave                      (custom order)

Set PHONUMSPY_SEARCH_MODE=all to query every configured backend and merge the
results instead of stopping at the first one (costs quota faster).
"""

import os
import time

import requests

DEFAULT_LIMIT = 10
TIMEOUT = 15
# DuckDuckGo throttles bursts, so keep site-by-site queries polite.
POLITE_DELAY = 1.0

_ORDER = {
    "brave": 0,
    "google": 1,
    "ddg": 2,
}

ALIASES = {
    "brave": "brave",
    "brave_search": "brave",
    "google": "google",
    "google_cse": "google",
    "cse": "google",
    "ddg": "ddg",
    "duckduckgo": "ddg",
    "duck": "ddg",
}


class BackendError(Exception):
    """A backend was unavailable, refused the query, or returned an error."""


def _brave(query, limit):
    key = os.environ.get("BRAVE_API_KEY", "").strip()
    if not key:
        raise BackendError("BRAVE_API_KEY is not set")
    try:
        response = requests.get(
            "https://api.search.brave.com/res/v1/web/search",
            params={"q": query, "count": min(limit, 20)},
            headers={"X-Subscription-Token": key, "Accept": "application/json"},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise BackendError(f"Brave request failed: {exc}") from exc
    if response.status_code == 401:
        raise BackendError("Brave rejected the key (401): check BRAVE_API_KEY")
    if response.status_code == 429:
        raise BackendError(
            "Brave quota or rate limit hit (429): the $5 monthly credit is about "
            "1,000 requests; check the plan dashboard"
        )
    if response.status_code != 200:
        raise BackendError(f"Brave returned HTTP {response.status_code}")
    data = response.json()
    return [
        item["url"] for item in data.get("web", {}).get("results", []) if item.get("url")
    ]


def _google(query, limit):
    key = os.environ.get("GOOGLE_API_KEY", "").strip()
    cx = os.environ.get("GOOGLE_CSE_ID", "").strip()
    if not (key and cx):
        raise BackendError("GOOGLE_API_KEY and GOOGLE_CSE_ID must both be set")
    try:
        response = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={"key": key, "cx": cx, "q": query, "num": min(limit, 10)},
            timeout=TIMEOUT,
        )
    except requests.RequestException as exc:
        raise BackendError(f"Google CSE request failed: {exc}") from exc
    if response.status_code in (400, 403):
        message = response.json().get("error", {}).get("message", "rejected the request")
        raise BackendError(f"Google CSE refused the query: {message}")
    if response.status_code == 429:
        raise BackendError("Google CSE quota used up (429): free tier is 100 queries/day")
    if response.status_code != 200:
        raise BackendError(f"Google CSE returned HTTP {response.status_code}")
    return [item["link"] for item in response.json().get("items", []) if item.get("link")]


def _ddg(query, limit):
    try:
        from ddgs import DDGS
    except ImportError as exc:  # pragma: no cover - dependency guard
        raise BackendError("the 'ddgs' package is not installed (pip install ddgs)") from exc

    last = None
    for attempt in range(3):
        try:
            results = DDGS().text(query, max_results=limit)
        except Exception as exc:
            # ddgs raises for a legitimately empty result set; that is not a failure.
            if "no results" in str(exc).lower():
                results = []
                break
            last = exc
            time.sleep(2 * (attempt + 1))  # DuckDuckGo throttles bursts
            continue
        time.sleep(POLITE_DELAY)
        return [item["href"] for item in results if item.get("href")]

    if last is not None:
        raise BackendError(f"DuckDuckGo failed after 3 attempts: {last}")
    time.sleep(POLITE_DELAY)
    return []


BACKENDS = {"brave": _brave, "google": _google, "ddg": _ddg}


def _requested_order():
    raw = os.environ.get("PHONUMSPY_ENGINE", "auto").strip().lower()
    names = [ALIASES.get(part.strip(), part.strip()) for part in raw.split(",") if part.strip()]
    if not names or names == ["auto"]:
        return ["brave", "google", "ddg"]
    unknown = [name for name in names if name not in BACKENDS]
    if unknown:
        raise BackendError(
            f"unknown PHONUMSPY_ENGINE value(s) {unknown}; use brave, google, or ddg"
        )
    return names


def _is_configured(name):
    if name == "brave":
        return bool(os.environ.get("BRAVE_API_KEY", "").strip())
    if name == "google":
        return bool(
            os.environ.get("GOOGLE_API_KEY", "").strip()
            and os.environ.get("GOOGLE_CSE_ID", "").strip()
        )
    return True  # DuckDuckGo needs nothing


def available_backends():
    """Names that have the credentials they need, in configured order."""
    return [name for name in _requested_order() if _is_configured(name)]


def active_engine():
    """Human-readable name of the backend search() will use first."""
    names = available_backends()
    return names[0] if names else "none"


NEEDS = {
    "brave": "set BRAVE_API_KEY",
    "google": "set GOOGLE_API_KEY and GOOGLE_CSE_ID",
    "ddg": "install the ddgs package",
}


def _no_backend_message():
    requested = _requested_order()
    wanted = ", ".join(f"{name} needs {NEEDS[name]}" for name in requested)
    return f"no usable search backend: {wanted}"


def search(query, limit=DEFAULT_LIMIT):
    """Return a list of URLs for one query, or [] when every backend says nothing.

    Raises BackendError only when no backend could be reached at all, so callers
    can tell "no results" apart from "search is broken".
    """
    order = available_backends()
    if not order:
        raise BackendError(_no_backend_message())
    merge_all = os.environ.get("PHONUMSPY_SEARCH_MODE", "").strip().lower() == "all"
    results, errors = [], []

    for name in order:
        try:
            found = BACKENDS[name](query, limit)
        except BackendError as exc:
            errors.append(f"{name}: {exc}")
            continue
        if merge_all:
            results.extend(found)
            continue
        return found

    if merge_all:
        seen, merged = set(), []
        for url in results:
            if url not in seen:
                seen.add(url)
                merged.append(url)
        if merged or not errors:
            return merged

    if errors and len(errors) == len(order):
        raise BackendError("; ".join(errors))
    return results
