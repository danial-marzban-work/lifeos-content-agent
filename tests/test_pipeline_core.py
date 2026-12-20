import gzip
import json
from datetime import datetime, timezone

import pytest


def test_collector_parses_only_text_posts_and_normalizes_missing_date():
    from fetch_telegram import parse_page

    html = """
    <div class="tgme_widget_message" data-post="sample_channel/1">
      <div class="tgme_widget_message_text">First <b>synthetic</b> post</div>
      <time datetime="2026-01-02T03:04:05+00:00"></time>
    </div>
    <div class="tgme_widget_message" data-post="sample_channel/2">
      <div class="tgme_widget_message_text">Second post without a timestamp</div>
    </div>
    <div class="tgme_widget_message" data-post="sample_channel/3"></div>
    """
    posts, before = parse_page(html, "sample_channel")
    assert before is None
    assert len(posts) == 2
    assert posts[0]["id"] == "sample_channel/1"
    assert "First" in posts[0]["text"] and "synthetic" in posts[0]["text"] and "post" in posts[0]["text"]
    assert posts[0]["date"].startswith("2026-01-02")
    assert posts[1]["date"] == ""
    assert posts[1]["link"] == "https://t.me/sample_channel/2"


def test_collector_rejects_empty_newest_page():
    from fetch_telegram import fetch

    monkey = pytest.MonkeyPatch()
    monkey.setattr("fetch_telegram.fetch_page", lambda url: "<html><body>changed markup</body></html>")
    try:
        with pytest.raises(RuntimeError, match="no messages at all"):
            fetch("sample_channel", set())
    finally:
        monkey.undo()


def test_collector_stops_when_newest_page_contains_only_seen_posts(monkeypatch):
    from fetch_telegram import fetch

    html = """
    <div class="tgme_widget_message" data-post="sample_channel/9">
      <div class="tgme_widget_message_text">Previously seen post</div>
    </div>
    <a class="tme_messages_more" href="?before=8">More</a>
    """
    calls = []
    monkeypatch.setattr("fetch_telegram.fetch_page", lambda url: calls.append(url) or html)
    result = fetch("sample_channel", {"sample_channel/9"})
    assert result == []
    assert len(calls) == 1


def test_profile_default_is_neutral():
    import analyze

    assert "no reader profile" in analyze.DEFAULT_ABOUT.lower()
    assert "ferdowsi" not in analyze.DEFAULT_ABOUT.lower()
    assert "amirkabir" not in analyze.DEFAULT_ABOUT.lower()


@pytest.mark.parametrize("value,expected", [
    (0, 0), (10, 10), (4.0, 4), (True, None), (False, None),
    ("7", None), (4.5, None), (-1, None), (11, None), (float("nan"), None),
    (float("inf"), None),
])
def test_analyzer_dimension_validation(value, expected):
    from analyze import _int_0_10
    assert _int_0_10(value) == expected


def test_analyzer_truncation_is_explicit_and_bounded():
    from analyze import prepare_text

    source = "A" * 500 + "TAIL"
    model_text, visible, truncated = prepare_text(source, max_chars=100)
    assert truncated is True
    assert len(model_text) <= 100
    assert "TAIL" in model_text
    assert "characters from the middle" in model_text
    assert visible.startswith("A")
    assert visible.endswith("TAIL")
    assert len(visible) < len(source)


def test_analyzer_preserves_short_source_without_truncation():
    from analyze import prepare_text

    source = "A short synthetic post."
    assert prepare_text(source, max_chars=100) == (source, source, False)


def test_analyzer_batches_respect_count_limit(monkeypatch):
    import analyze

    monkeypatch.setattr(analyze, "BATCH", 2)
    posts = [{"id": f"sample/{i}", "text": "short post"} for i in range(5)]
    batches = analyze.plan_batches(posts)
    assert [len(batch) for batch in batches] == [2, 2, 1]
    assert [p["id"] for batch in batches for p in batch] == [p["id"] for p in posts]


def test_analyzer_retries_empty_gemini_candidates_and_fails_closed(monkeypatch):
    import analyze

    class Response:
        status_code = 200
        headers = {}

        @staticmethod
        def json():
            return {"candidates": []}

    calls = []
    monkeypatch.setattr(analyze.requests, "post", lambda *a, **k: calls.append(1) or Response())
    monkeypatch.setattr(analyze.time, "sleep", lambda seconds: None)
    with pytest.raises(analyze.TransientGeminiError):
        analyze.ask_gemini([{"id": "sample/1", "text": "synthetic"}], "neutral profile")
    assert len(calls) == analyze.MAX_ATTEMPTS
    assert analyze.LAST_GEMINI_DIAGNOSTIC["category"] == "no_candidate"


def test_policy_skips_conflict_of_interest_even_with_high_score():
    import content_policy

    decision, reason = content_policy.decide({
        "id": "sample/1", "score": 10, "conflict_of_interest": True,
        "category": "news", "topic": "ai_tools",
    })
    assert (decision, reason) == ("skip", "conflict_of_interest")


def test_policy_holds_malformed_conflict_flag():
    import content_policy

    decision, reason = content_policy.decide({
        "id": "sample/2", "score": 10, "conflict_of_interest": "yes",
        "category": "news", "topic": "ai_tools",
    })
    assert (decision, reason) == ("hold", "invalid_conflict_flag")


def test_policy_holds_malformed_topic_instead_of_guessing():
    import content_policy

    decision, reason = content_policy.decide({
        "id": "sample/3", "score": 10, "category": "news", "topic": ["ai_tools"],
    })
    assert (decision, reason) == ("hold", "invalid_topic_or_category")


def test_policy_rejects_non_integer_score_and_booleans():
    import content_policy

    for score in (True, 8.5, "9", None):
        decision, reason = content_policy.decide({
            "id": "sample/4", "score": score, "category": "news", "topic": "ai_tools",
        })
        assert (decision, reason) == ("hold", "no_valid_score")


def test_policy_caps_promotional_scoring():
    import content_policy

    dims = {
        "personal_relevance": 10, "general_importance": 10, "practical_value": 10,
        "credibility": 10, "information_density": 10, "timeliness": 10,
    }
    score, adjustments = content_policy.compute_score(dims, "promo")
    assert score <= content_policy.PROMO_MAX_SCORE
    assert "promo_cap" in adjustments


def test_selection_does_not_mutate_candidates_and_prioritizes_score():
    from selection import select_items

    candidates = [
        {"id": "sample/1", "score": 2},
        {"id": "sample/2", "score": 10},
        {"id": "sample/3", "score": 9},
        {"id": "sample/4", "score": 8},
        {"id": "sample/5", "score": 1},
    ]
    before = [dict(x) for x in candidates]
    chosen = select_items(candidates, 3, oldest_slots=1)
    assert len(chosen) == 3
    assert chosen[0]["id"] == "sample/2"
    assert candidates == before


def test_failure_state_quarantines_after_bounded_attempts(tmp_path):
    import failure_state

    state = {}
    for attempt in range(1, failure_state.MAX_ATTEMPTS + 1):
        entry = failure_state.record_failure(state, "sample/1", "invalid_output",
                                             now=f"2026-01-0{attempt}T00:00:00Z")
    assert entry["attempts"] == failure_state.MAX_ATTEMPTS
    assert entry["quarantined"] is True
    path = tmp_path / "failures.json"
    failure_state.save_state(str(path), state)
    assert failure_state.load_state(str(path))["sample/1"]["quarantined"] is True


def test_failure_state_refuses_malformed_existing_state(tmp_path):
    import failure_state

    path = tmp_path / "failures.json"
    path.write_text('{"sample/1":{"attempts":0}}', encoding="utf-8")
    with pytest.raises(failure_state.FailureStateError):
        failure_state.load_state(str(path))


def test_json_atomic_write_preserves_old_file_if_replace_fails(tmp_path, monkeypatch):
    import jsonio

    target = tmp_path / "state.json"
    target.write_text('{"old": true}', encoding="utf-8")

    def fail_replace(source, destination):
        raise OSError("synthetic replace failure")

    monkeypatch.setattr(jsonio.os, "replace", fail_replace)
    with pytest.raises(OSError, match="synthetic replace failure"):
        jsonio.write_json_atomic(str(target), {"new": True})
    assert json.loads(target.read_text(encoding="utf-8")) == {"old": True}
    assert not list(tmp_path.glob(".tmp-*"))


def test_archive_reader_fails_closed_on_corrupt_archive(tmp_path):
    import maintenance

    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    with gzip.open(archive_dir / "broken.json.gz", "wt", encoding="utf-8") as handle:
        handle.write("{not json")
    with pytest.raises(RuntimeError, match="cannot read archive"):
        maintenance.archived_ids(str(archive_dir))


def test_archive_reader_returns_only_string_ids(tmp_path):
    import maintenance

    archive_dir = tmp_path / "archive"
    archive_dir.mkdir()
    with gzip.open(archive_dir / "valid.json.gz", "wt", encoding="utf-8") as handle:
        json.dump([{"id": "sample/1"}, {"id": "sample/2"}], handle)
    assert maintenance.archived_ids(str(archive_dir)) == {"sample/1", "sample/2"}


def test_message_formatter_never_drops_original_link():
    from message_format import format_item

    record = {
        "id": "sample/1", "score": 8, "category": "news",
        "summary": "This is a sufficiently long synthetic summary for a reader.",
        "why": "A useful reason.", "action": "Try the documented steps.",
    }
    link = "https://t.me/sample/1"
    message = format_item(1, 1, record, link, False, limit=500)
    assert link in message
    assert len(message) <= 500


def test_message_formatter_fails_when_mandatory_link_cannot_fit():
    from message_format import MessageTooLong, format_item

    record = {
        "id": "sample/2", "score": 8, "category": "news",
        "summary": "A sufficiently long synthetic summary for a test.",
    }
    with pytest.raises(MessageTooLong):
        format_item(1, 1, record, "https://example.test/" + "x" * 200, False, limit=80)


def test_runtime_guard_refuses_non_main_and_unexpected_events():
    import runtime_guard

    base = {"GITHUB_ACTIONS": "true", "GITHUB_REF": "refs/heads/main",
            "GITHUB_EVENT_NAME": "workflow_dispatch"}
    assert runtime_guard.refusal(base) == ""
    assert "not 'refs/heads/main'" in runtime_guard.refusal(
        dict(base, GITHUB_REF="refs/heads/feature"))
    assert "not one of" in runtime_guard.refusal(
        dict(base, GITHUB_EVENT_NAME="pull_request"))
    assert runtime_guard.refusal({"GITHUB_ACTIONS": "false"}) == ""
