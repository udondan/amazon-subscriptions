import re
from typing import ClassVar

from amazon_subscriptions.locales.base import SubscriptionLocale
from amazon_subscriptions.models import IntervalUnit, ListPriceType, SubscriptionStatus

_MONTH_NAMES = [
    "january", "february", "march", "april", "may", "june",
    "july", "august", "september", "october", "november", "december",
]  # fmt: skip


class EnglishSubscriptionLocale(SubscriptionLocale):
    """The Subscribe & Save pages in English, as every storefront that offers English shows them.

    Dates are read in both orders, "1 Oct" and "Oct 1", and amounts as "1,234.56".
    """

    MONTHS: ClassVar[dict[str, int]] = {
        **{name: number for number, name in enumerate(_MONTH_NAMES, 1)},
        **{name[:3]: number for number, name in enumerate(_MONTH_NAMES, 1)},
        "sept": 9,
    }
    DATE_PATTERNS: ClassVar[list[str]] = [
        # 1 Oct, 1st October 2026, Thu, 1 Oct
        r"(?<![\d.,])(?P<day>\d{1,2})(?:st|nd|rd|th)?\s+(?P<month>{months})\.?(?![a-z])(?:,?\s+(?P<year>\d{4}))?(?!\d)",
        # Oct 1, October 1st, 2026, Thu, Oct 1
        r"(?<![a-z])(?P<month>{months})\.?\s+(?P<day>\d{1,2})(?:st|nd|rd|th)?(?![\d.,]\d)(?:,?\s+(?P<year>\d{4}))?(?!\d)",
    ]

    NEXT_DELIVERY_PREFIX = "Next delivery:"
    # amazon.de; amazon.com since December 2026
    TILE_ACTION_TEXTS: ClassVar[list[str]] = ["Edit or cancel", "Edit"]
    # TODO(#41): capture tiles of paused and unavailable subscriptions to fill this
    STATUS_TEXTS: ClassVar[dict[str, SubscriptionStatus]] = {}
    ARRIVAL_PREFIX = "Arriving"
    # amazon.com since December 2026, amazon.de
    DEADLINE_PREFIXES: ClassVar[list[str]] = ["Edit date until", "Last day to edit"]

    QUANTITY_INTERVAL_RE = re.compile(
        r"(\d+) units? every (?:(\d+) )?(day|days|week|weeks|month|months)", re.IGNORECASE
    )
    INTERVAL_UNITS: ClassVar[dict[str, IntervalUnit]] = {
        "day": IntervalUnit.DAY, "days": IntervalUnit.DAY,
        "week": IntervalUnit.WEEK, "weeks": IntervalUnit.WEEK,
        "month": IntervalUnit.MONTH, "months": IntervalUnit.MONTH,
    }  # fmt: skip
    DISCOUNT_PERCENT_RE = re.compile(r"Saving (\d{1,2}) ?%", re.IGNORECASE)
    ITEM_COUNT_RE = re.compile(r"(\d+) items?\b")
    # "Saving €10.58 - Max savings unlocked" and amazon.com's "Saving $1.30 on 1 subscription - Increase Savings", not
    # the "Saving 15%" of an item
    SAVINGS_RE = re.compile(r"\bSaving (?!\d+ ?%)((?:(?! - | on \d).)+)", re.IGNORECASE)
    MAX_DISCOUNT_UNLOCKED_TEXT = "Max savings unlocked"
    SUBSTITUTE_ALERT_TEXTS: ClassVar[list[str]] = ["Backup product will be shipped"]

    UNIT_PRICE_RE = re.compile(r"(.+?) per (.+)")
    # TODO(#42): capture the label of the lowest price of the last 30 days to add it. In October 2026, no product page
    # of amazon.de showed it, in German either.
    LIST_PRICE_TYPES: ClassVar[dict[str, ListPriceType]] = {
        "RRP": ListPriceType.RRP,
        "Was": ListPriceType.WAS,
    }
    # "Get it faster" is a faster delivery of the same offer, not an alternative offer.
    ALTERNATIVE_OFFERS_CAPTIONS: ClassVar[list[str]] = ["Another way to buy"]
    THIS_ITEM_LABEL = "This item:"

    AMOUNT_RE = re.compile(r"(-?(?:\d{1,3}(?:,\d{3})+|\d+))(?:\.(\d{1,2}))?")
    THOUSANDS_SEPARATOR = ","
