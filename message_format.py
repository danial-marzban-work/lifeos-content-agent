"""The text of one report message, shared by send_telegram.py and send_bale.py (Package 11).

Both messengers call format_item() from here, so they can never drift apart: the same analysis item gives the same
text for both.

What a message shows (a part that has nothing to say is simply left out):
  header        first message of a run only: how many items, and that nothing here was verified independently
  meta line     n/total, category (Persian), final score, and the personal / general dimensions when the record has them
  source line   original channel and publication date (Jalali, Tehran time); no date is ever invented
  summary       what the post says
  caveats       the conditions that decide whether the reader can actually use the thing
  why / action / income idea
  verification  only when the analysis flagged a claim; says plainly that NO independent check was done
  link          the original post

Length: Telegram and Bale accept about 4096 characters; MESSAGE_LIMIT (4000) keeps a safety margin. Nothing is ever
cut silently, neither here nor in the senders. This module fits the text to the limit: the meta line, the source line
and the link are never dropped; then income idea, action and why are given up in that order; then the caveats are
reduced (with a visible note how many are missing); the summary is shortened last, with "..." and a pointer to the
original post. If the mandatory parts (metadata, a readable summary, the original link) still do not fit, format_item()
raises MessageTooLong instead of cutting. The senders refuse any text longer than MESSAGE_LIMIT without making a request
(message_too_long, not delivered), and send_queue.deliver() handles MessageTooLong before a delivery-ledger intent is
opened: nothing is sent and the post gets a normal message_too_long strike for that destination.

Direction: every text line starts with U+200F (right-to-left mark) so that a line that happens to begin with a Latin
word (a product name) is still laid out right to left. The link line has none.
"""
import datetime

MESSAGE_LIMIT = 4000
RLM = "\u200f"

CATEGORY_LABEL = {"news": "خبر", "tool": "ابزار", "tutorial": "آموزش", "idea": "ایده", "promo": "تبلیغ", "other": "سایر"}
TOPIC_LABEL = {"career_income": "فرصت شغلی و درآمد", "skills_education": "مهارت‌آموزی", "ai_tools": "ابزار هوش مصنوعی",
               "research_tech": "پژوهش و فناوری", "university": "دانشگاه و تحصیل", "data_programming": "داده و برنامه‌نویسی",
               "security_web": "امنیت و وب", "general_news": "خبر مهم", "low_value": "کم‌ارزش", "other": "سایر"}
MONEY_LABEL = {"low": "کم", "medium": "متوسط", "high": "زیاد"}
JALALI_MONTHS = ("فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور",
                 "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند")
TEHRAN = datetime.timezone(datetime.timedelta(hours=3, minutes=30))     # Iran has no daylight saving time since 2022

HEADER_NOTE = "ℹ️ خلاصه‌ها فقط بر پایه‌ی متن پست‌اند؛ راستی‌آزمایی مستقل انجام نشده است."
TRUNCATED_NOTE = "⚠️ متن اصلی بسیار بلند بود؛ فقط بخشی از آن تحلیل شد."
NO_CHECK_PREFIX = "🔍 بررسی مستقل انجام نشده: "
NO_CHECK_DEFAULT = "برخی ادعاهای پست تأیید نشده‌اند."
FACTS_TITLE = "📌 نکات کلیدی:"
UNVERIFIED_TITLE = "❓ ادعاهای تأییدنشده:"
PRIORITY_TAG = "🔴 اولویت بالا"
LOW_CREDIBILITY_NOTE = "⚠️ اعتبار ادعاهای این پست پایین ارزیابی شد."
CONFLICT_NOTE = "ℹ️ این پست تبلیغاتی است یا احتمال تعارض منافع دارد."
CAVEATS_TITLE = "⚠️ محدودیت‌ها و شرایط:"
CUT_NOTE = "ℹ️ برای جزئیات کامل، پست اصلی را ببینید."


def gregorian_to_jalali(gy, gm, gd):
    """Gregorian date -> (year, month, day) in the Jalali calendar (the standard 33-year-cycle arithmetic)."""
    cumulative = (0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334)
    gy2 = gy + 1 if gm > 2 else gy
    days = (355666 + 365 * gy + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400 + gd + cumulative[gm - 1])
    jy = -1595 + 33 * (days // 12053)
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        return jy, 1 + days // 31, 1 + days % 31
    return jy, 7 + (days - 186) // 30, 1 + (days - 186) % 30


def jalali_date(value):
    """'26 آذر 1405' for an ISO date or date-time string (a time with an offset is read in Tehran time), or None for
    anything missing or unreadable. Never a guess."""
    if not isinstance(value, str) or not value.strip():
        return None
    text = value.strip()
    try:
        if len(text) == 10:
            day = datetime.date.fromisoformat(text)
        else:
            moment = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
            if moment.tzinfo is not None:
                moment = moment.astimezone(TEHRAN)
            day = moment.date()
    except ValueError:
        return None
    jy, jm, jd = gregorian_to_jalali(day.year, day.month, day.day)
    return f"{jd} {JALALI_MONTHS[jm - 1]} {jy}"


class MessageTooLong(ValueError):
    """The parts that must never be cut (header, channel and date line, a readable summary, the original link) do not
    fit into the limit. Raised instead of cutting anything silently: a corrupted link is worse than no message."""


MIN_SUMMARY = 40     # a message whose summary would be shorter than this has lost its point: fail instead


def _strings(value):
    return [x.strip() for x in value if isinstance(x, str) and x.strip()] if isinstance(value, list) else []


def _clip(text, limit):
    """`text` cut at a word boundary to at most `limit` characters, ending with an ellipsis if it was cut."""
    if len(text) <= limit:
        return text
    if limit <= 1:
        return "…"[:max(limit, 0)]
    cut = text[:limit - 1]
    space = cut.rfind(" ")
    if space >= limit // 2:
        cut = cut[:space]
    return cut.rstrip() + "…"


def _text(value):
    return value.strip() if isinstance(value, str) else ""


def _channel(a, post):
    channel = _text((post or {}).get("channel"))
    if not channel:
        pid = _text(a.get("id"))
        channel = pid.split("/", 1)[0] if "/" in pid else ""
    return channel


def _assemble(p):
    """The message text from the parts (`p` is the dict built by format_item)."""
    lines = []
    if p["header"]:
        lines += [f"📌 گزارش LifeOS — {p['total']} مطلب", RLM + HEADER_NOTE, ""]
    lines.append(RLM + p["meta"])
    if p["title"]:
        lines.append(RLM + "📰 " + p["title"])
    if p["source"]:
        lines.append(RLM + p["source"])
    lines += ["", RLM + p["summary"]]
    if p["facts"]:
        lines += ["", RLM + FACTS_TITLE] + [RLM + "• " + f for f in p["facts"]]
    if p["truncated"]:
        lines += ["", RLM + TRUNCATED_NOTE]
    if p["caveats"] or p["caveats_missing"]:
        lines += ["", RLM + CAVEATS_TITLE]
        lines += [RLM + "• " + c for c in p["caveats"]]
        if p["caveats_missing"]:
            lines.append(RLM + f"• … و {p['caveats_missing']} شرط دیگر (متن کامل در پست اصلی)")
    for icon, key in (("💡", "why"), ("🎯", "action"), ("💰", "money")):
        if p[key]:
            lines += ["", RLM + f"{icon} {p[key]}"]
    if p["check"]:
        lines += ["", RLM + p["check"]]
    if p["unverified"]:
        lines += [RLM + UNVERIFIED_TITLE] + [RLM + "• " + c for c in p["unverified"]]
    lines += [RLM + w for w in p["warnings"]]
    if p["cut_note"]:
        lines += ["", RLM + CUT_NOTE]
    if p["link"]:
        lines += ["", "🔗 " + p["link"]]
    return "\n".join(lines)


def format_item(index, total, a, link, with_header, post=None, limit=MESSAGE_LIMIT):
    """The message for analysis item `a`. `post` (the item's record from posts.json) supplies channel and date; both
    are optional. Works for records written before Package 11 (no dimensions, caveats or notes)."""
    category = _text(a.get("category"))
    topic = a.get("topic")
    label = TOPIC_LABEL[topic] if topic in TOPIC_LABEL else CATEGORY_LABEL.get(category, category)
    meta = f"{index}/{total} · {label} · امتیاز {a['score']}"
    if all(isinstance(a.get(k), int) and not isinstance(a.get(k), bool)
           for k in ("personal_relevance", "general_importance")):
        meta += f" (شخصی {a['personal_relevance']} · عمومی {a['general_importance']})"
    if a.get("decision") == "priority":
        meta += " · " + PRIORITY_TAG

    channel = _channel(a, post)
    date = jalali_date((post or {}).get("date"))
    source = " · ".join(x for x in ((f"📢 {channel}" if channel else ""), date or "") if x)

    raw_caveats = a.get("caveats")
    caveats = [c.strip() for c in raw_caveats if isinstance(c, str) and c.strip()] if isinstance(raw_caveats, list) else []

    money = a.get("money", "none")
    money_idea = _text(a.get("money_idea"))
    money_line = f"درآمد ({MONEY_LABEL[money]}): {money_idea}" if money in MONEY_LABEL and money_idea else ""

    check = ""
    if a.get("needs_check") is True or _text(a.get("verification_note")):    # a note is never hidden by the flag
        check = NO_CHECK_PREFIX + (_text(a.get("verification_note")) or NO_CHECK_DEFAULT)

    summary = _text(a.get("summary"))
    facts = [f for f in _strings(a.get("key_facts")) if f not in summary][:4]
    unverified = _strings(a.get("unverified_claims"))
    warnings = []
    credibility = a.get("credibility")
    if isinstance(credibility, int) and not isinstance(credibility, bool) and credibility <= 4:
        warnings.append(LOW_CREDIBILITY_NOTE)
    if a.get("conflict_of_interest") is True or category == "promo":
        warnings.append(CONFLICT_NOTE)

    p = {"title": _text(a.get("title")), "facts": facts, "unverified": unverified, "warnings": warnings,
         "header": with_header, "total": total, "meta": meta, "source": source,
         "summary": _text(a.get("summary")), "truncated": a.get("source_truncated") is True,
         "caveats": caveats, "caveats_missing": 0, "why": _text(a.get("why")), "action": _text(a.get("action")),
         "money": money_line, "check": check, "cut_note": False, "link": _text(link)}

    def too_long():
        return len(_assemble(p)) > limit

    if too_long() and p["facts"]:                       # the key facts repeat the summary: first to go
        p["facts"] = []
    if too_long():
        for key in ("money", "action", "why"):          # least important first
            p[key] = ""
            if not too_long():
                break
    if too_long() and p["unverified"]:
        p["unverified"] = [_clip(c, 160) for c in p["unverified"][:2]]
    if too_long() and len(p["check"]) > 160:
        p["check"] = _clip(p["check"], 160)
    if too_long() and p["caveats"]:
        # Keep as many caveats as fit, each at most 300 characters; say how many are missing. Caveats are the
        # conditions of use, so they are cut only after everything else optional is gone.
        p["cut_note"] = True
        kept = [_clip(c, 300) for c in p["caveats"]]
        p["caveats"] = list(kept)
        while len(p["caveats"]) > 1 and too_long():
            p["caveats"].pop()
            p["caveats_missing"] = len(kept) - len(p["caveats"])
    if too_long():
        p["cut_note"] = True
        room = limit - (len(_assemble(p)) - len(p["summary"]))
        if room < min(MIN_SUMMARY, len(p["summary"])):
            raise MessageTooLong(f"message for {_text(a.get('id'))!r} cannot fit {limit} characters: "
                                 "its mandatory parts (metadata, link) leave no room for the summary")
        p["summary"] = _clip(p["summary"], room)
    text = _assemble(p)
    if len(text) > limit or (p["link"] and not text.endswith("🔗 " + p["link"])):
        raise MessageTooLong(f"message for {_text(a.get('id'))!r} cannot fit {limit} characters without cutting "
                             "its link or metadata")
    return text
