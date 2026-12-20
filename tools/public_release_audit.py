#!/usr/bin/env python3
"""Conservative public-release scanner. Findings require human review."""
import argparse
import re
from pathlib import Path

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache"}
DENIED_DIRS = {"data", "review_out", "audit_out", "delivery-state"}
DENIED_FILES = {"profile.json", "profile.md", ".env"}
PATTERNS = {
    "telegram_token": re.compile(r"\b\d{6,}:[A-Za-z0-9_-]{25,}\b"),
    "github_token": re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    "google_key": re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
    "private_key": re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"),
    "chat_id_literal": re.compile(r"""(?i)\b(?:chat_id|CHAT_ID)\s*[:=]\s*['"]?-?\d{6,}"""),
}


def scan(root):
    root = Path(root).resolve()
    findings = []
    for path in root.rglob("*"):
        rel = path.relative_to(root)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if path.is_dir():
            continue
        if any(part in DENIED_DIRS for part in rel.parts) or path.name in DENIED_FILES:
            findings.append((str(rel), "forbidden_path"))
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for kind, pattern in PATTERNS.items():
            for match in pattern.finditer(content):
                line = content.count("\n", 0, match.start()) + 1
                findings.append((f"{rel}:{line}", kind))
    return findings


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default=".")
    args = parser.parse_args()
    results = scan(args.root)
    for path, kind in results:
        print(f"{kind}: {path}")
    print(f"findings: {len(results)}")
    raise SystemExit(1 if results else 0)
