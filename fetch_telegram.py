import json
import os
import re
import time
import requests
from bs4 import BeautifulSoup

import maintenance
import runtime_guard
from jsonio import write_json_atomic

CHANNELS = [item.strip().lstrip("@") for item in os.environ.get("TELEGRAM_CHANNELS", "").split(",") if item.strip()]
DATA_FILE = "data/posts.json"
STATUS_FILE = "data/last_run.json"
ARCHIVE_DIR = "data/archive"

MAX_ATTEMPTS = 2          # per HTTP request, for transient network errors
MAX_EXTRA_PAGES = 2       # how many extra ("before=") pages to follow per channel per run
PAGE_URL = "https://t.me/s/{channel}"
PAGE_URL_BEFORE = "https://t.me/s/{channel}?before={before}"

BEFORE_RE = re.compile(r"[?&]before=(\d+)")


def fetch_page(url):
    """Fetch one listing page with a small bounded retry for transient
    network errors (timeouts, connection resets). Does not retry on HTTP
    error status codes other than a handful of transient ones."""
    last_error = None
    for attempt in range(MAX_ATTEMPTS):
        try:
            r = requests.get(url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
        except (requests.ConnectionError, requests.Timeout) as e:
            last_error = e
            time.sleep(5 * (attempt + 1))
            continue
        if r.status_code in (500, 502, 503, 504):
            last_error = RuntimeError(f"transient status {r.status_code}")
            time.sleep(5 * (attempt + 1))
            continue
        r.raise_for_status()
        return r.text
    raise RuntimeError(f"failed to fetch {url} after {MAX_ATTEMPTS} attempts: {last_error}")


def parse_page(html_text, channel):
    """Return (posts, before_id_for_older_page_or_None)."""
    posts, before_id, _ = _parse_page(html_text, channel)
    return posts, before_id


def _parse_page(html_text, channel):
    """Return (posts, before_id_for_older_page_or_None, message_count).

    message_count is the number of message elements on the page, whether or
    not they have text (a photo-only message is an element without text and
    yields no post). fetch() uses it to tell "this page has no messages at
    all" (layout change, private or blocked channel) from "nothing to keep".
    """
    soup = BeautifulSoup(html_text, "html.parser")
    posts = []
    messages = soup.select(".tgme_widget_message")
    for m in messages:
        pid = m.get("data-post")
        text_el = m.select_one(".tgme_widget_message_text")
        time_el = m.select_one("time")
        if not pid or not text_el:
            continue
        posts.append({
            "id": pid,
            "channel": channel,
            "text": text_el.get_text("\n").strip(),
            # A <time> element WITHOUT a datetime attribute made .get() return None, which was stored as JSON null
            # (57 of 388 real posts). The documented value for "no date" is "" (see data_report.py).
            "date": (time_el.get("datetime") if time_el else "") or "",
            "link": f"https://t.me/{pid}",
        })

    before_id = None
    more_link = soup.select_one("a.tme_messages_more") or soup.select_one(".tme_messages_more_link")
    if more_link and more_link.get("href"):
        match = BEFORE_RE.search(more_link["href"])
        if match:
            before_id = match.group(1)
    return posts, before_id, len(messages)


def fetch(channel, seen):
    """Fetch new posts for one channel. Starts at the newest page; only
    follows older ("before=") pages when the newest page was entirely new
    posts, which signals the backlog may run deeper than one page. Stops as
    soon as a page yields nothing new, so it never re-walks history we
    already have and never produces duplicates."""
    all_new = []
    url = PAGE_URL.format(channel=channel)
    pages_fetched = 0

    while True:
        html_text = fetch_page(url)
        posts, before_id, message_count = _parse_page(html_text, channel)
        pages_fetched += 1

        # The NEWEST page of a channel with any history always lists
        # messages. A page without a single message element means Telegram
        # changed its markup, or the channel is private, blocked or renamed.
        # Treating that as "no new posts" would hide the failure forever, so
        # it is raised and recorded under `errors` like any fetch failure.
        # (Older pages may legitimately be empty: that is the end of history.)
        if pages_fetched == 1 and message_count == 0:
            raise RuntimeError(
                "the newest page has no messages at all "
                "(Telegram layout change, or private/blocked/renamed channel?)")

        # The same post listed twice on one page is kept once.
        unique_posts, ids_on_page = [], set()
        for p in posts:
            if p["id"] not in ids_on_page:
                ids_on_page.add(p["id"])
                unique_posts.append(p)
        posts = unique_posts

        page_new = [p for p in posts if p["id"] not in seen]
        for p in page_new:
            seen.add(p["id"])
        all_new.extend(page_new)

        entire_page_was_new = len(posts) > 0 and len(page_new) == len(posts)
        can_go_further = before_id and pages_fetched <= MAX_EXTRA_PAGES
        if not (entire_page_was_new and can_go_further):
            break
        url = PAGE_URL_BEFORE.format(channel=channel, before=before_id)

    return all_new


def load_status():
    if os.path.exists(STATUS_FILE):
        with open(STATUS_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_status(status):
    write_json_atomic(STATUS_FILE, status)


def main():
    if not CHANNELS:
        raise SystemExit("Set TELEGRAM_CHANNELS to a comma-separated list of public channel usernames.")
    os.makedirs("data", exist_ok=True)
    # Every run starts with an EMPTY status. data/last_run.json is shared by
    # all steps (fetch, analyze, send, send_bale), and each step only
    # overwrites its own key. Without this reset, a step that crashes or is
    # skipped leaves the PREVIOUS run's numbers in place, and the status
    # report would present them as this run's result (a false success).
    # Done first, before anything that can fail (e.g. loading posts.json).
    save_status({})
    old = []
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            old = json.load(f)
    seen = {p["id"] for p in old}
    # Posts moved to data/archive/ by maintenance.py are still "seen": without
    # this, a pruned post still listed on the channel page would be fetched
    # and analysed again. No archive directory -> empty set (same behaviour
    # as before). A damaged archive raises here, BEFORE anything is written:
    # failing loudly is safer than re-fetching old posts.
    seen |= maintenance.archived_ids(ARCHIVE_DIR)

    new = []
    per_channel = {}
    errors = {}
    for ch in CHANNELS:
        try:
            ch_new = fetch(ch, seen)
            new.extend(ch_new)
            per_channel[ch] = len(ch_new)
        except Exception as e:
            # A channel failing to fetch is NOT the same as a channel with
            # zero new posts -- record it as an error, not as a 0, so the
            # status report never hides a real collection failure behind
            # "nothing new".
            print(f"channel {ch} failed: {e}")
            errors[ch] = str(e)

    # Partial results are always kept: whatever channels succeeded still get
    # saved, even if others failed.
    all_posts = old + new
    write_json_atomic(DATA_FILE, all_posts)

    status = load_status()
    status["fetch"] = {"new": len(new), "total": len(all_posts),
                        "per_channel": per_channel, "errors": errors}
    save_status(status)
    print(f"{len(new)} new posts, {len(all_posts)} total, {len(errors)} channel error(s)")


if __name__ == "__main__":
    # Under GitHub Actions only: refuse any ref but main and any unexpected event (runtime_guard.py).
    runtime_guard.require(runtime_guard.PIPELINE_EVENTS)
    main()
