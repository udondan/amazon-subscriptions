"""The pages of amazon.com, parsed with the same English locale as amazon.de."""

import logging
from datetime import date
from decimal import Decimal

import pytest

from amazon_subscriptions.locales.base import SubscriptionLocale
from amazon_subscriptions.models import Interval, IntervalUnit, Subscription, SubscriptionStatus, UpcomingDelivery
from amazon_subscriptions.parse import (
    match_deliveries,
    parse_delivery_cards,
    parse_delivery_page,
    parse_subscriptions,
)
from tests.conftest import COM_TODAY, read_fixture

COM_LANDING = "com/landing.html"


@pytest.fixture(scope="module")
def subscriptions(com: SubscriptionLocale) -> list[Subscription]:
    return parse_subscriptions(read_fixture(COM_LANDING), com, COM_TODAY)


@pytest.fixture(scope="module")
def cards(com: SubscriptionLocale) -> list[UpcomingDelivery]:
    return parse_delivery_cards(read_fixture(COM_LANDING), com)


@pytest.fixture(scope="module")
def deliveries(com: SubscriptionLocale) -> list[UpcomingDelivery]:
    return [parse_delivery_page(read_fixture(f"com/delivery-{n}.html"), com) for n in (1, 2)]


def months(every: int) -> Interval:
    return Interval(every=every, unit=IntervalUnit.MONTH)


def test_subscriptions(subscriptions: list[Subscription]) -> None:
    assert [s.asin for s in subscriptions] == ["B0TEST0019", "B0TEST0020", "B0TEST0021", "B0TEST0022"]
    assert [s.interval for s in subscriptions] == [months(1), months(3), months(3), months(6)]
    assert [s.next_delivery_date for s in subscriptions] == [
        date(2026, 12, 21),
        date(2027, 1, 21),
        date(2027, 1, 21),
        date(2027, 5, 21),
    ]
    for subscription in subscriptions:
        assert subscription.subscription_id.startswith("SNST0_")
        assert subscription.product_url == f"/dp/{subscription.asin}"
        assert subscription.title and subscription.title.startswith("Product ")
        assert subscription.quantity == 1
        assert subscription.status == SubscriptionStatus.ACTIVE
        assert subscription.currency == "USD"
        assert subscription.price is None
        assert subscription.parse_errors == []


def test_delivery_cards(cards: list[UpcomingDelivery]) -> None:
    assert [(c.date, c.change_deadline) for c in cards] == [
        (date(2026, 12, 21), date(2026, 12, 15)),
        (date(2027, 1, 21), date(2027, 1, 15)),
    ]
    assert [c.discount_tier and c.discount_tier.item_count for c in cards] == [1, 3]
    for card in cards:
        assert card.currency == "USD"
        assert card.delivery_bundle_id
        assert card.url and card.url.startswith("/auto-deliveries/?")
        assert card.parse_errors == []


def test_delivery_card_arriving_today(com: SubscriptionLocale, caplog: pytest.LogCaptureFixture) -> None:
    # On the day of the delivery the card has no date, so the date of its URL is taken, without a warning
    landing = read_fixture(COM_LANDING)
    assert landing.count("Arriving Mon, Dec 21") == 1
    with caplog.at_level(logging.WARNING):
        cards = parse_delivery_cards(landing.replace("Arriving Mon, Dec 21", "Arriving today"), com)
    assert [(c.date, c.change_deadline) for c in cards] == [
        (date(2026, 12, 21), date(2026, 12, 15)),
        (date(2027, 1, 21), date(2027, 1, 15)),
    ]
    assert caplog.records == []


def test_delivery_card_unreadable_arrival_date_logs_warning(
    com: SubscriptionLocale, caplog: pytest.LogCaptureFixture
) -> None:
    # A date that is there but can't be read still warns
    landing = read_fixture(COM_LANDING)
    with caplog.at_level(logging.WARNING):
        cards = parse_delivery_cards(landing.replace("Arriving Mon, Dec 21", "Arriving Mon, Dec 21, Dec 22"), com)
    assert cards[0].date == date(2026, 12, 21)
    assert "more than one date" in caplog.text


def test_delivery_card_edit_date_until(com: SubscriptionLocale) -> None:
    # Since December 2026, amazon.com writes the change deadline as "Edit date until Jan 15"
    landing = read_fixture(COM_LANDING)
    for old, new in [
        ("Last day to edit Tue, Dec 15", "Edit date until Dec 15"),
        ("Last day to edit Fri, Jan 15", "Edit date until Jan 15"),
    ]:
        assert landing.count(old) == 1
        landing = landing.replace(old, new)
    cards = parse_delivery_cards(landing, com)
    assert [c.change_deadline for c in cards] == [date(2026, 12, 15), date(2027, 1, 15)]


def test_delivery_pages(deliveries: list[UpcomingDelivery], subscriptions: list[Subscription]) -> None:
    titles = [s.title for s in subscriptions]
    assert [d.date for d in deliveries] == [date(2026, 12, 21), date(2027, 1, 21)]
    assert [d.change_deadline for d in deliveries] == [date(2026, 12, 15), date(2027, 1, 15)]
    assert [[i.title for i in d.items] for d in deliveries] == [titles[:1], titles[:3]]
    for delivery in deliveries:
        # Not priced yet, Amazon prices a delivery only close to its date
        assert delivery.total is None
        assert delivery.currency == "USD"
        assert delivery.parse_errors == []
        for item in delivery.items:
            assert item.quantity == 1
            assert item.price is None
            assert item.discount_percent == 5
            assert not item.substitute


def test_match_deliveries(com: SubscriptionLocale) -> None:
    subscriptions = parse_subscriptions(read_fixture(COM_LANDING), com, COM_TODAY)
    deliveries = [parse_delivery_page(read_fixture(f"com/delivery-{n}.html"), com) for n in (1, 2)]
    match_deliveries(subscriptions, deliveries)
    by_id = {s.subscription_id: s for s in subscriptions}
    for delivery in deliveries:
        for item in delivery.items:
            assert item.subscription_id in by_id
            assert item.asin == by_id[item.subscription_id].asin
            assert item.interval == by_id[item.subscription_id].interval


def test_priced_delivery_page(com: SubscriptionLocale, subscriptions: list[Subscription]) -> None:
    # The first delivery again, 10 days before its date: Amazon has priced it by now
    delivery = parse_delivery_page(read_fixture("com/delivery-priced.html"), com)
    assert (delivery.date, delivery.change_deadline) == (date(2026, 12, 21), date(2026, 12, 15))
    assert [i.title for i in delivery.items] == [subscriptions[0].title]
    assert [(i.price, i.discount_percent) for i in delivery.items] == [(Decimal("24.70"), 5)]
    assert delivery.total == Decimal("24.70")
    assert delivery.discount_tier is not None
    assert delivery.discount_tier.savings == Decimal("1.30")
    assert delivery.discount_tier.max_discount_unlocked is False
    assert delivery.currency == "USD"
    assert delivery.parse_errors == []


#: The amazon.com overview captured on 2026-12-21: the tiles' button reads "Edit", the first delivery card "Arriving
#: today" and the others "Edit date until ..."
COM_EDIT_LANDING = "com/landing-edit.html"
COM_EDIT_TODAY = date(2026, 12, 21)


def test_subscriptions_with_the_edit_button_are_active(com: SubscriptionLocale) -> None:
    subscriptions = parse_subscriptions(read_fixture(COM_EDIT_LANDING), com, COM_EDIT_TODAY)
    assert len(subscriptions) == 5
    for subscription in subscriptions:
        assert subscription.status == SubscriptionStatus.ACTIVE
        assert subscription.raw_status_text is None
        assert subscription.parse_errors == []


def test_delivery_cards_of_the_edit_landing_page(com: SubscriptionLocale) -> None:
    cards = parse_delivery_cards(read_fixture(COM_EDIT_LANDING), com)
    assert [(c.date, c.change_deadline) for c in cards] == [
        (date(2026, 12, 21), None),
        (date(2027, 1, 21), date(2027, 1, 15)),
        (date(2027, 2, 21), date(2027, 2, 15)),
    ]
