"""Archive and retention helpers used by the Telegram collector.

This module stores only local runtime data under data/. It does not call external services.
"""
import gzip
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone

import failure_state
from jsonio import TMP_PREFIX, write_bytes_atomic, write_json_atomic


def archived_ids(archive_dir):
    """Return post IDs present in compressed JSON archives, failing closed on corruption."""
    ids = set()
    if not os.path.isdir(archive_dir):
        return ids
    for name in sorted(os.listdir(archive_dir)):
        if not name.endswith(".json.gz"):
            continue
        path = os.path.join(archive_dir, name)
        try:
            with gzip.open(path, "rt", encoding="utf-8") as handle:
                records = json.load(handle)
        except (OSError, EOFError, UnicodeError, ValueError) as exc:
            raise RuntimeError(f"cannot read archive {name}: {type(exc).__name__}") from None
        if not isinstance(records, list):
            raise RuntimeError(f"archive {name} is not a JSON list")
        for record in records:
            if not isinstance(record, dict) or not isinstance(record.get("id"), str):
                raise RuntimeError(f"archive {name} contains a malformed record")
            ids.add(record["id"])
    return ids


def _digest(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def prune_posts(posts, analysis, sent, keep_days=180, now=None):
    """Partition old records from active state without deleting their contents."""
    now = now or datetime.now(timezone.utc)
    cutoff = now - timedelta(days=keep_days)
    keep, archive = [], []
    for post in posts:
        raw = post.get("date")
        try:
            stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
            if stamp.tzinfo is None:
                stamp = stamp.replace(tzinfo=timezone.utc)
        except (AttributeError, TypeError, ValueError):
            keep.append(post)
            continue
        if stamp >= cutoff:
            keep.append(post)
        else:
            archive.append(post)
    return keep, archive


def write_archive(path, records):
    """Write a compressed archive atomically."""
    payload = json.dumps(records, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    import tempfile
    fd, temp_path = tempfile.mkstemp(dir=directory, prefix=TMP_PREFIX, suffix=".gz")
    try:
        with os.fdopen(fd, "wb") as raw:
            with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as zipped:
                zipped.write(payload)
            raw.flush()
            os.fsync(raw.fileno())
        os.replace(temp_path, path)
    except BaseException:
        try:
            os.unlink(temp_path)
        except OSError:
            pass
        raise
    return _digest(payload)
