# Illustrative synthetic example

This example is fabricated to explain the data flow. It is not a real channel post or a recorded model response.

## Synthetic source post

- ID: `demo_channel/42`
- Date: `2026-01-15T10:00:00Z`
- Text: "A sample tutorial explains a reproducible way to clean a small CSV file with Python."

## Simplified analysis shape

```json
{
  "id": "demo_channel/42",
  "category": "tutorial",
  "topic": "data_programming",
  "summary": "A tutorial describes a reproducible CSV-cleaning workflow in Python.",
  "personal_relevance": 6,
  "general_importance": 5,
  "practical_value": 8,
  "timeliness": 7,
  "credibility": 7,
  "information_density": 8,
  "needs_check": false,
  "conflict_of_interest": false
}
```

The application validates model fields and calculates its own score; it does not trust a score returned by the model. The actual accepted schema contains additional required and optional fields. See `analyze.py` and `content_policy.py`.

## Important

- A model summary is not independent verification.
- A high score is not a guarantee of truth or usefulness.
- Real channel content and reader profiles may contain personal or sensitive information; keep runtime files local.
