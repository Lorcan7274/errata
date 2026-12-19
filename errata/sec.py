"""Polite SEC client: fixed User-Agent, <=5 requests/second, backoff, on-disk cache keyed by URL."""

import gzip
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

RAW = Path(__file__).resolve().parent.parent / "data" / "raw"
MIN_INTERVAL = 0.25
BACKOFF = [10, 30, 60, 120, 300, 600]

_session = requests.Session()
_last = 0.0


def user_agent() -> str:
    email = os.environ.get("email", "").strip()
    if not email:
        sys.exit("Set email in the environment before fetching from SEC.")
    name = subprocess.run(
        ["git", "config", "user.name"], capture_output=True, text=True, check=True
    ).stdout.strip()
    return f"{name} <{email}>"


def _path(url: str) -> Path:
    h = hashlib.sha256(url.encode()).hexdigest()
    return RAW / h[:2] / h


def cached(url: str) -> bool:
    p = _path(url)
    return p.with_suffix(".gz").exists() or p.with_suffix(".404").exists()


def get(url: str, backoff: list[int] = BACKOFF) -> bytes | None:
    """Return the response body, or None on 404. Every response is cached."""
    global _last
    p = _path(url)
    if p.with_suffix(".gz").exists():
        return gzip.decompress(p.with_suffix(".gz").read_bytes())
    if p.with_suffix(".404").exists():
        return None
    headers = {"User-Agent": user_agent(), "Accept-Encoding": "gzip, deflate"}
    for wait in [*backoff, None]:
        time.sleep(max(0.0, _last + MIN_INTERVAL - time.monotonic()))
        _last = time.monotonic()
        try:
            r = _session.get(url, headers=headers, timeout=120)
        except requests.RequestException as e:
            status, err = None, str(e)
        else:
            status, err = r.status_code, r.reason
        if status in (200, 404):
            break
        if wait is None:
            raise RuntimeError(f"giving up on {url}: {status} {err}")
        if status is not None and r.headers.get("Retry-After", "").isdigit():
            wait = max(wait, int(r.headers["Retry-After"]))
        print(f"  {status} {err} on {url}, sleeping {wait}s", file=sys.stderr)
        time.sleep(wait)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(RAW / "urls.tsv", "a") as f:
        f.write(f"{p.name}\t{status}\t{url}\n")
    if status == 404:
        p.with_suffix(".404").touch()
        return None
    tmp = p.with_suffix(".tmp")
    tmp.write_bytes(gzip.compress(r.content))
    tmp.rename(p.with_suffix(".gz"))
    return r.content


def get_json(url: str) -> dict | None:
    body = get(url)
    return None if body is None else json.loads(body)
