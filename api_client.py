"""Sequential HTTP client with a local request budget and response cache."""

import hashlib
import json
import os
import sqlite3
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import urlsplit

import requests
from dotenv import load_dotenv
from filelock import FileLock, Timeout

PROJECT_DIR = Path(__file__).resolve().parent
LOCAL_DIR = PROJECT_DIR / ".local"
TARGET_LIMIT = 150
REQUEST_TIMEOUT = (5, 30)  # Connect and read timeouts in seconds.
RETRY_DELAYS = (2, 4)
RETRY_STATUSES = {429, 502}


class APIError(Exception):
    """An error whose message is safe to show in the terminal."""


def attempt_ledger():
    database = LOCAL_DIR / "responses.sqlite3"
    if not database.exists():
        return []
    with closing(sqlite3.connect(database.resolve().as_uri() + "?mode=ro", uri=True)) as db:
        return db.execute(
            "SELECT id, operation, status, duration_seconds FROM attempts ORDER BY id"
        ).fetchall()


def attempt_counts(rows):
    counts = {}
    for operation in ("retrieval", "generation", "judge"):
        attempts = [row for row in rows if row[1] == operation]
        statuses = {}
        for _, _, status, _ in attempts:
            label = str(status) if status is not None else "no_http_status"
            statuses[label] = statuses.get(label, 0) + 1
        counts[operation] = {
            "attempts": len(attempts), "http_status_counts": statuses,
            "total_request_seconds": sum(row[3] or 0 for row in attempts),
        }
    return counts


def setting(name):
    value = os.getenv(name, "").strip()
    if not value:
        raise APIError(f"Set {name} in the local .env file.")
    return value


def endpoint(base_setting, route):
    base = setting(base_setting).rstrip("/")
    try:
        parts = urlsplit(base)
        if (
            parts.scheme in {"http", "https"} and parts.hostname
            and parts.username is None and parts.password is None
            and not parts.query and not parts.fragment
        ):
            if parts.path.endswith("/v1"):
                return base + route.removeprefix("/v1")
            return base + route
    except ValueError:
        pass
    raise APIError(f"{base_setting} must be an HTTP(S) base URL without credentials, query, or fragment.")


def load_config():
    load_dotenv(PROJECT_DIR / ".env")
    return {
        "retrieval": endpoint("RAG_BASE_URL", "/v1/context"),
        "generation": endpoint("RAG_BASE_URL", "/v1/chat/completions"),
        "judge": endpoint("JUDGE_BASE_URL", "/v1/chat/completions"),
        "rag_key": setting("RAG_API_KEY"),
        "judge_key": setting("JUDGE_API_KEY"),
        "judge_model": setting("JUDGE_MODEL"),
    }


def retrieve(config, query, *, use_cache=True, cache_only=False):
    return post("retrieval", config["retrieval"], config["rag_key"],
                {"query": query}, use_cache=use_cache, cache_only=cache_only)


def generate(config, query, *, use_cache=True, cache_only=False):
    return post("generation", config["generation"], config["rag_key"],
                {"messages": [{"role": "user", "content": query}]},
                use_cache=use_cache, cache_only=cache_only)


def judge(config, prompt, *, model=None, use_cache=True, cache_only=False):
    payload = {
        "model": model or config["judge_model"],
        "messages": [{"role": "user", "content": prompt}],
    }
    return post("judge", config["judge"], config["judge_key"], payload,
                use_cache=use_cache, cache_only=cache_only)


def post(operation, url, key, payload, *, use_cache, cache_only=False, return_http_errors=False):
    fingerprint = hashlib.sha256(
        json.dumps([operation, url, key, payload], sort_keys=True).encode("utf-8")
    ).hexdigest()
    try:
        LOCAL_DIR.mkdir(exist_ok=True)
        # Serialize requests across processes, including cache lookup and retries.
        with FileLock(LOCAL_DIR / "requests.lock", timeout=5):
            with closing(sqlite3.connect(LOCAL_DIR / "responses.sqlite3")) as db:
                db.execute("""
                    CREATE TABLE IF NOT EXISTS attempts (
                        id INTEGER PRIMARY KEY,
                        operation TEXT NOT NULL,
                        fingerprint TEXT NOT NULL,
                        status INTEGER,
                        duration_seconds REAL,
                        body BLOB
                    )
                """)
                if use_cache or cache_only:
                    cached = db.execute("""
                        SELECT status, duration_seconds, body FROM attempts
                        WHERE fingerprint = ? AND (
                            status BETWEEN 200 AND 299 OR
                            (? AND status BETWEEN 400 AND 499 AND status != 429)
                        )
                        ORDER BY id DESC LIMIT 1
                    """, (fingerprint, return_http_errors)).fetchone()
                    if cached:
                        status, duration, body = cached
                        return result(status, duration, body, cached=True)
                if cache_only:
                    raise APIError(f"{operation}: cached response unavailable.")
                return send_attempts(db, operation, fingerprint, url, key, payload,
                                     return_http_errors=return_http_errors)
    except (OSError, sqlite3.Error, Timeout):
        raise APIError(f"{operation}: local request storage is unavailable or busy.") from None


def send_attempts(db, operation, fingerprint, url, key, payload, *, return_http_errors=False):
    with requests.Session() as session:
        session.trust_env = False  # Use only the configured bearer token.
        for attempt in range(len(RETRY_DELAYS) + 1):
            if operation != "judge":
                count = db.execute(
                    "SELECT COUNT(*) FROM attempts WHERE operation != 'judge'"
                ).fetchone()[0]
                if count >= TARGET_LIMIT:
                    raise APIError(f"{operation}: the {TARGET_LIMIT}-attempt target limit was reached.")

            # Commit before sending so interrupted requests still count.
            request_id = db.execute(
                "INSERT INTO attempts (operation, fingerprint) VALUES (?, ?)",
                (operation, fingerprint),
            ).lastrowid
            db.commit()
            started = time.perf_counter()
            try:
                response = session.post(
                    url, json=payload, headers={"Authorization": f"Bearer {key}"},
                    timeout=REQUEST_TIMEOUT, allow_redirects=False,
                )
            except requests.RequestException:
                db.execute("UPDATE attempts SET duration_seconds = ? WHERE id = ?",
                           (time.perf_counter() - started, request_id))
                db.commit()
                raise APIError(f"{operation}: request failed before a complete response arrived.") from None

            duration = time.perf_counter() - started
            status, body = response.status_code, response.content
            db.execute("""
                UPDATE attempts SET status = ?, duration_seconds = ?, body = ?
                WHERE id = ?
            """, (status, duration, body, request_id))
            db.commit()

            if status in RETRY_STATUSES and attempt < len(RETRY_DELAYS):
                delay = RETRY_DELAYS[attempt]
                retry_after = response.headers.get("Retry-After")
                if retry_after:
                    # Leave longer or date-based waits for a later run.
                    if not retry_after.isascii() or not retry_after.isdecimal() or len(retry_after) > 2:
                        if return_http_errors:
                            return result(status, duration, body, cached=False)
                        raise APIError(f"{operation}: HTTP {status}, retry deferred.")
                    delay = max(delay, int(retry_after))
                    if delay > 10:
                        if return_http_errors:
                            return result(status, duration, body, cached=False)
                        raise APIError(f"{operation}: HTTP {status}, retry deferred.")
                time.sleep(delay)
                continue
            if not return_http_errors and not 200 <= status < 300:
                raise APIError(f"{operation}: HTTP {status} after {duration:.3f}s.")
            return result(status, duration, body, cached=False)


def result(status, duration, body, *, cached):
    try:
        response = json.loads(body)
    except ValueError:
        response = body
    return {
        "status_code": status,
        "duration_seconds": duration,
        "cached": cached,
        "response": response,
    }
