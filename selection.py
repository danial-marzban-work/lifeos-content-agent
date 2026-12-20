"""Which pending items go out in one run (shared by send_telegram.py and
send_bale.py, so the two messengers can never drift apart).

Policy
------
* `candidates` are the items the send decision (content_policy.eligible, Package 13) already accepted:
  "normal" or "priority". This module has no score filter of its own; held or skipped items never reach it, and
  they are never deleted. The score is shown in the message.
* At most `limit` items go out per run (MAX_ITEMS in each script).
* Pure "highest score first" would let a steady stream of high-scoring posts
  keep a low-scoring post at the back of the queue for ever (starvation). So
  the slots are shared:
    - most slots (limit - OLDEST_SLOTS) go to the highest scores, so good
      posts keep a clear priority;
    - OLDEST_SLOTS slots go to the OLDEST pending items regardless of score.
  The oldest pending item is therefore sent in every run in which anything is
  sent, and the number of older pending items shrinks by at least
  OLDEST_SLOTS per run (new arrivals are always newer). So, when sends
  succeed, an item with k older pending items is sent within
  ceil(k / OLDEST_SLOTS) + 1 runs. Nothing is ever dropped or marked as sent
  here.
* No new data file or schema is needed: "oldest" is the order in which the
  posts were fetched, i.e. their position in data/posts.json.
"""

OLDEST_SLOTS = 3


def select_items(candidates, limit, oldest_slots=OLDEST_SLOTS):
    """Pick the items to send in this run.

    `candidates` are the pending analysis items in ARRIVAL order (oldest
    first). Returns at most `limit` of them, in DISPLAY order: highest score
    first, ties in arrival order. The input list is not modified.
    """
    if limit <= 0 or not candidates:
        return []

    if len(candidates) <= limit:
        chosen = set(range(len(candidates)))
    else:
        oldest_n = min(max(oldest_slots, 0), limit)
        score_n = limit - oldest_n
        # Highest score first; ties go to the older item.
        by_score = sorted(range(len(candidates)), key=lambda i: (-candidates[i]["score"], i))

        chosen = set(by_score[:score_n])
        # The oldest items NOT already chosen by score. Because there are
        # more candidates than `limit`, there are always enough of them, so
        # exactly `limit` items end up chosen.
        taken_as_oldest = 0
        for i in range(len(candidates)):             # oldest first
            if taken_as_oldest == oldest_n:
                break
            if i not in chosen:
                chosen.add(i)
                taken_as_oldest += 1

    return [candidates[i] for i in sorted(chosen, key=lambda i: (-candidates[i]["score"], i))]
