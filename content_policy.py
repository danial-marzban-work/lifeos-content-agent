"""Scoring, topics, the send decision and duplicate detection (Package 13).

Everything that can be tuned lives in the CONFIG block below, in one place. Nothing here calls a model or the network:
the model only fills the six 0-10 dimensions (analyze.py); this module turns them into the final score, the send
decision and the explanations, deterministically.

Dimensions (each an integer 0-10)
    personal_relevance   how much it matters for THIS reader (profile, studies, career)
    general_importance   how much it matters for an informed technology user in general
    practical_value      can the reader learn or do something concrete with it
    timeliness           how fresh/urgent it is (capped by Python: undated, stale, old)
    credibility          how far the claims can be relied on (source behaviour, evidence, conflict of interest)
    information_density  how much specific, useful content the post really contains

Final score (0-10, integer)
    base = round-half-up( sum(weight_i * dimension_i) / 100 )
    then, in this order, the rules that make the score more than a blind average:
      importance_floor  a credible, substantial post that is very important in general cannot fall below
                        general_importance - 3 (a big public event stays visible although it is off the reader's path)
      synergy           +1 when practical value and personal relevance are both high and the post is credible
      thin_cap          information_density <= 2   -> at most 4
      doubtful_cap      credibility <= 3           -> at most 4
      promo_cap         category promo             -> at most 2
    The applied rules are stored with the record (`score_adjustments`) so every score can be explained.

Send decision (decide(); a pure function of the stored record, so thresholds can change without re-running the model)
    skip      duplicate, promotional, score <= SKIP_MAX_SCORE, or no substance. NOTHING is deleted: the record stays in
              analysis.json and is never marked as sent.
    hold      score between SKIP_MAX_SCORE and NORMAL_MIN_SCORE: kept for review, not sent in the regular run.
    normal    score >= NORMAL_MIN_SCORE
    priority  score >= PRIORITY_MIN_SCORE, or a security/privacy warning with general_importance >= SECURITY_PRIORITY_MIN
    Only normal and priority items are offered to selection.py (7 highest + 3 oldest); if there are only two of them,
    two messages go out.
"""
import re

# ------------------------------------------------------------------ CONFIG (the one place to tune)
WEIGHTS = {
    "personal_relevance": 25,
    "general_importance": 20,
    "practical_value": 20,
    "timeliness": 10,
    "credibility": 15,
    "information_density": 10,
}
DIMENSIONS = tuple(WEIGHTS)
LEGACY_DIMENSIONS = ("personal_relevance", "general_importance", "practical_value", "timeliness")

IMPORTANCE_FLOOR_MIN_IMPORTANCE = 8     # general_importance needed for the floor ...
IMPORTANCE_FLOOR_MIN_CREDIBILITY = 5    # ... together with these two
IMPORTANCE_FLOOR_MIN_DENSITY = 4
IMPORTANCE_FLOOR_OFFSET = 3             # floor = general_importance - 3
SYNERGY_MIN_PRACTICAL = 8
SYNERGY_MIN_PERSONAL = 6
SYNERGY_MIN_CREDIBILITY = 5
THIN_DENSITY_MAX = 2
THIN_CAP = 4
DOUBTFUL_CREDIBILITY_MAX = 3
DOUBTFUL_CAP = 4
PROMO_MAX_SCORE = 2
INCOME_CLAIM_MAX_CREDIBILITY = 4        # an income claim without evidence in the post is never "credible"

UNDATED_MAX_TIMELINESS = 5              # no valid date: never "fresh"
STALE_MAX_TIMELINESS = 3                # the model says the content is old news / a repost
AGE_TIMELINESS_CAPS = ((14, 10), (60, 7), (180, 5))   # (age in days up to, cap); older: OLD_MAX_TIMELINESS
OLD_MAX_TIMELINESS = 3

SKIP_MAX_SCORE = 2
NORMAL_MIN_SCORE = 5
PRIORITY_MIN_SCORE = 7
SECURITY_PRIORITY_MIN = 8
NO_SUBSTANCE_MAX_DENSITY = 2
NO_SUBSTANCE_MAX_IMPORTANCE = 4

DUP_WINDOW = 800                        # how many earlier posts a post is compared with
DUP_MIN_TOKENS = 8                      # shorter texts only match when identical after normalising
DUP_JACCARD = 0.80
DUP_CONTAINMENT = 0.90                  # a short post fully contained in a longer one
DUP_CONTAINMENT_MIN_TOKENS = 12
DUP_ENTITY_JACCARD = 0.60               # same product/company names ...
DUP_ENTITY_TEXT_JACCARD = 0.15          # ... only a little shared wording (a retelling uses other words) ...
DUP_ENTITY_MIN_SHARED = 2               # at least two shared names (a channel signature or one famous name is not enough)
DUP_ENTITY_MIN_NUMBERS = 2              # ... and the same (at least two) numbers: one story told twice

# ------------------------------------------------------------------ topics
TOPICS = ("career_income", "skills_education", "ai_tools", "research_tech", "university",
          "data_programming", "security_web", "general_news", "low_value", "other")
TOPIC_FROM_CATEGORY = {"news": "general_news", "tool": "ai_tools", "tutorial": "skills_education",
                       "idea": "career_income", "promo": "low_value", "other": "other"}

DECISIONS = ("priority", "normal", "hold", "skip")


def topic_of(record):
    """The record's topic; records without one (legacy) get it from their category."""
    topic = record.get("topic")
    if isinstance(topic, str) and topic in TOPICS:          # type first: a list/dict is unhashable
        return topic
    category = record.get("category")
    return TOPIC_FROM_CATEGORY.get(category, "other") if isinstance(category, str) else "other"


def malformed_label_fields(record):
    """Names of `topic` / `category` that are present but not text (list, dict, number...). `None`/missing is a
    legitimate legacy shape and is not malformed. Used to hold such records instead of guessing a topic."""
    return [name for name in ("topic", "category") if record.get(name) is not None and not isinstance(record[name], str)]


# ------------------------------------------------------------------ score
def _round_half_up(total):
    return (total + 50) // 100


def compute_score(dims, category="other"):
    """-> (score, adjustments). `dims` holds the six validated integers."""
    p, g = dims["personal_relevance"], dims["general_importance"]
    v, c, d = dims["practical_value"], dims["credibility"], dims["information_density"]
    score = _round_half_up(sum(WEIGHTS[k] * dims[k] for k in WEIGHTS))
    rules = []
    if (g >= IMPORTANCE_FLOOR_MIN_IMPORTANCE and c >= IMPORTANCE_FLOOR_MIN_CREDIBILITY
            and d >= IMPORTANCE_FLOOR_MIN_DENSITY and score < g - IMPORTANCE_FLOOR_OFFSET):
        score = g - IMPORTANCE_FLOOR_OFFSET
        rules.append("importance_floor")
    if v >= SYNERGY_MIN_PRACTICAL and p >= SYNERGY_MIN_PERSONAL and c >= SYNERGY_MIN_CREDIBILITY:
        score += 1
        rules.append("synergy")
    if d <= THIN_DENSITY_MAX and score > THIN_CAP:
        score = THIN_CAP
        rules.append("thin_cap")
    if c <= DOUBTFUL_CREDIBILITY_MAX and score > DOUBTFUL_CAP:
        score = DOUBTFUL_CAP
        rules.append("doubtful_cap")
    if category == "promo" and score > PROMO_MAX_SCORE:
        score = PROMO_MAX_SCORE
        rules.append("promo_cap")
    return max(0, min(10, score)), rules


def timeliness_cap(has_date, age_days=None, stale=False):
    """The highest timeliness Python allows. 10 means 'no extra limit'."""
    cap = 10
    if not has_date:
        cap = min(cap, UNDATED_MAX_TIMELINESS)
    elif age_days is not None:
        for days, limit in AGE_TIMELINESS_CAPS:
            if age_days <= days:
                cap = min(cap, limit)
                break
        else:
            cap = min(cap, OLD_MAX_TIMELINESS)
    if stale:
        cap = min(cap, STALE_MAX_TIMELINESS)
    return cap


# ------------------------------------------------------------------ income claims
_INCOME = re.compile(
    r"(کسب[\s\u200c]*(?:و[\s\u200c]*کار[\s\u200c]*)?درآمد|درآمد[\s\u200c]*(?:ماهانه|ماهیانه|روزانه|دلاری|تضمینی|میلیونی|غیرفعال)"
    r"|پول[\s\u200c]*(?:در|در[\s\u200c]*)?بیار|پولساز|ثروتمند[\s\u200c]*شو|میلیون[\s\u200c]*تومان[\s\u200c]*(?:در|هر)[\s\u200c]*(?:ماه|روز|هفته)"
    r"|(?:earn|make|making|earning)\s+\$?\s*\d|passive income|make money|\$\s*\d[\d,]*\s*(?:/|per|a)\s*(?:month|day|week|hour)"
    r"|\d[\d,]*\s*(?:dollars|usd)\s*(?:/|per|a)\s*(?:month|day|week))", re.IGNORECASE)


def has_income_claim(text):
    """True when the post itself claims that a reader can earn money (a claim of the SOURCE, never verified here)."""
    return bool(_INCOME.search(text or ""))


# ------------------------------------------------------------------ send decision
def decide(record, duplicate_of=None):
    """-> (decision, reason). `reason` is a stable English code; message_format/README explain the codes."""
    if duplicate_of:
        return "skip", "duplicate"
    if malformed_label_fields(record):
        return "hold", "invalid_topic_or_category"          # never sent on a guessed topic; the record stays as it is
    if record.get("category") == "promo" or topic_of(record) == "low_value":
        return "skip", "promotional"
    # Sponsored / affiliate / referral / own-product content never enters the delivery queue, whatever its score.
    # A flag that is present but not a real boolean (hand-edited or corrupt record) is held, never sent.
    conflict = record.get("conflict_of_interest", False)
    if not isinstance(conflict, bool):
        return "hold", "invalid_conflict_flag"
    if conflict:
        return "skip", "conflict_of_interest"
    score = record.get("score")
    if not isinstance(score, int) or isinstance(score, bool):
        return "hold", "no_valid_score"
    d, g = record.get("information_density"), record.get("general_importance")
    if (isinstance(d, int) and isinstance(g, int) and d <= NO_SUBSTANCE_MAX_DENSITY
            and g <= NO_SUBSTANCE_MAX_IMPORTANCE):
        return "skip", "no_substance"
    if score <= SKIP_MAX_SCORE:
        return "skip", "very_low_score"
    if topic_of(record) == "security_web" and isinstance(g, int) and g >= SECURITY_PRIORITY_MIN \
            and score >= NORMAL_MIN_SCORE:
        return "priority", "security_warning"
    if score >= PRIORITY_MIN_SCORE:
        return "priority", "high_score"
    if score >= NORMAL_MIN_SCORE:
        return "normal", "score"
    return "hold", "below_send_threshold"


# ------------------------------------------------------------------ duplicates
_NOISE = re.compile(r"https?://\S+|www\.\S+|@\w+|#\w+|[\u200c\u200d\u200e\u200f\u202a-\u202e\u2066-\u2069\ufe0f]")
_WORD = re.compile(r"[\w\u0600-\u06ff]+", re.UNICODE)
_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")
_ENTITY = re.compile(r"[A-Za-z][A-Za-z0-9.+-]{2,}")
_ENTITY_STOP = {"the", "and", "for", "with", "this", "that", "from", "your", "you", "are", "how", "new", "free",
                "app", "web", "pro", "plus"}


def normalise(text):
    return _NOISE.sub(" ", (text or "").translate(_DIGITS)).lower()


def fingerprint(text):
    """(token set, number set, entity set, normalised string) of a post."""
    norm = normalise(text)
    tokens = _WORD.findall(norm)
    numbers = {t for t in tokens if t.isdigit()}
    words = {t for t in tokens if not t.isdigit() and len(t) > 2}      # 1-2 letter words (می، با، به) carry no topic
    entities = {e.lower() for e in _ENTITY.findall(norm)
                if e.lower() not in _ENTITY_STOP and "." not in e}      # a site/channel signature is not a topic
    return words, numbers, entities, " ".join(tokens)


def _jaccard(a, b):
    return len(a & b) / len(a | b) if a and b else 0.0


def is_duplicate(fa, fb):
    """Two fingerprints describe the same post/story. Different numbers (a price, a version, a date) always mean
    'not a duplicate', so a follow-up with new figures is never merged with the original."""
    words_a, nums_a, ents_a, norm_a = fa
    words_b, nums_b, ents_b, norm_b = fb
    if nums_a != nums_b:
        return False
    if norm_a and norm_a == norm_b:
        return True
    smaller, larger = (words_a, words_b) if len(words_a) <= len(words_b) else (words_b, words_a)
    if min(len(words_a), len(words_b)) < DUP_MIN_TOKENS:
        return False
    if _jaccard(words_a, words_b) >= DUP_JACCARD:
        return True
    if len(smaller) >= DUP_CONTAINMENT_MIN_TOKENS and len(smaller & larger) / len(smaller) >= DUP_CONTAINMENT:
        return True
    return (len(nums_a) >= DUP_ENTITY_MIN_NUMBERS and len(ents_a & ents_b) >= DUP_ENTITY_MIN_SHARED
            and _jaccard(ents_a, ents_b) >= DUP_ENTITY_JACCARD
            and _jaccard(words_a, words_b) >= DUP_ENTITY_TEXT_JACCARD)


def find_duplicates(posts):
    """`posts`: the posts in ARRIVAL order (oldest first). -> {later_id: earliest_id}. The earliest post of a group is
    the original; every later copy points at it. Only the last DUP_WINDOW earlier posts are compared."""
    prints, found = [], {}
    for post in posts:
        pid = post.get("id")
        fp = fingerprint(post.get("text", ""))
        for oid, ofp in prints[-DUP_WINDOW:]:
            if is_duplicate(fp, ofp):
                found[pid] = found.get(oid, oid)
                break
        prints.append((pid, fp))
    return found


# ------------------------------------------------------------------ what a sender offers to selection.py
def eligible(candidates, posts_in_order):
    """Split the pending analysis records into those that may be sent now and the rest.

    `candidates` are analysis records (arrival order); `posts_in_order` is data/posts.json. Returns
    (eligible, decisions) where `eligible` are COPIES of the normal/priority records with `decision` and
    `decision_reason` added (nothing is written back to analysis.json) and `decisions` maps every candidate id to
    (decision, reason). A duplicate is only judged against its original: if the original is itself pending and
    eligible, only the original goes out."""
    dups = find_duplicates(posts_in_order)
    decisions, out = {}, []
    for a in candidates:
        decision, reason = decide(a, dups.get(a["id"]))
        decisions[a["id"]] = (decision, reason)
        if decision in ("normal", "priority"):
            out.append(dict(a, decision=decision, decision_reason=reason))
    return out, decisions
