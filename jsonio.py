"""Atomic file writing shared by the pipeline scripts.

Why: the scripts used to open the target with mode "w" and then call
json.dump(). "w" truncates the file immediately, so a crash, a timeout kill
or a serialization error half-way through leaves an empty or half-written
file. The next run then fails on json.load(), and because the workflow's
"Save results" step runs even after a failure, the damaged file could also be
committed. write_json_atomic() serializes FIRST, writes to a temporary file
in the same directory, flushes it to disk and only then renames it over the
target (os.replace is atomic on the same filesystem). At every moment the
target is either the complete old file or the complete new file.
"""
import json
import os
import tempfile

# Temporary files start with this prefix; .gitignore ignores it so a file
# left behind by a hard kill can never be committed by `git add data`.
TMP_PREFIX = ".tmp-"


def write_text_atomic(path, text):
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=TMP_PREFIX, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        # mkstemp creates the file with mode 0600; data files are normally
        # world-readable like the ones the old open() created.
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def write_bytes_atomic(path, data):
    """Same guarantees as write_text_atomic, for binary content (the
    compressed archives of maintenance.py)."""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(dir=directory, prefix=TMP_PREFIX, suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass
        raise


def write_json_atomic(path, data):
    # Serialize before touching the filesystem: if `data` cannot be
    # serialized, nothing is created and the existing file stays intact.
    write_text_atomic(path, json.dumps(data, ensure_ascii=False, indent=2))
