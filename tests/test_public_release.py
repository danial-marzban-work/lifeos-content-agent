import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_collector_has_no_owner_channel_defaults():
    import fetch_telegram
    assert fetch_telegram.CHANNELS == []


def test_analyzer_default_profile_is_neutral():
    import analyze
    profile = analyze.DEFAULT_ABOUT.lower()
    assert "ferdowsi" not in profile
    assert "amirkabir" not in profile
    assert "industrial engineering" not in profile
    assert "no reader profile" in profile


def test_runtime_data_and_profile_are_ignored():
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8")
    for entry in ("data/", "profile.md", ".env", "docs/index.html"):
        assert entry in ignore


def test_offline_ci_does_not_configure_real_delivery():
    workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    for forbidden in ("GEMINI_API_KEY", "TELEGRAM_BOT_TOKEN", "BALE_BOT_TOKEN", "schedule:"):
        assert forbidden not in workflow
    assert "pytest" in workflow


def test_no_owner_operational_files_are_present():
    for path in ("profile.json", "data/posts.json", "data/analysis.json", "docs/index.html"):
        assert not (ROOT / path).exists()


def test_selection_is_deterministic():
    import selection
    candidates = [
        {"id": "synthetic/1", "score": 4},
        {"id": "synthetic/2", "score": 9},
        {"id": "synthetic/3", "score": 6},
        {"id": "synthetic/4", "score": 8},
        {"id": "synthetic/5", "score": 5},
    ]
    assert selection.select_items(candidates, 3) == selection.select_items(candidates, 3)
    assert len(selection.select_items(candidates, 3)) == 3


def test_scoring_stays_within_documented_range():
    import content_policy
    item = {
        "personal_relevance": 7, "general_importance": 8, "practical_value": 7,
        "timeliness": 6, "credibility": 8, "information_density": 7,
        "category": "tutorial",
    }
    score, adjustments = content_policy.compute_score({key: value for key, value in item.items() if key != "category"}, item["category"])
    assert isinstance(score, int)
    assert 0 <= score <= 10
    assert isinstance(adjustments, list)
