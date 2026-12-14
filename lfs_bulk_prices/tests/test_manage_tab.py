"""The add-on's tab on the product management page: served by django-lfs under /manage/, listed only for products
with the bulk prices calculator, and saving it stores the price tiers."""

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.urls import reverse

from lfs.catalog.models import Product
from lfs_bulk_prices.models import BulkPrice

BULK = "lfs_bulk_prices.calculator.BulkPricesCalculator"
GROSS = "lfs.gross_price.calculator.GrossPriceCalculator"


@pytest.fixture
def admin_client(client, db):
    call_command("lfs_init")
    client.force_login(get_user_model().objects.create_superuser("admin", "admin@example.com", "x"))
    return client


def make_product(calculator: str) -> Product:
    return Product.objects.create(name="Board", slug="board", sku="B1", price=10, active=True, price_calculator=calculator)


def tab_url(product: Product) -> str:
    return reverse("lfs_manage_product_tab", kwargs={"id": product.pk, "key": "bulk_prices"})


def test_tab_is_listed_for_products_with_bulk_prices(admin_client):
    product = make_product(BULK)

    content = admin_client.get(reverse("lfs_manage_product_data", args=[product.pk])).content.decode()

    assert tab_url(product) in content


def test_tab_is_not_listed_for_other_products(admin_client):
    product = make_product(GROSS)

    content = admin_client.get(reverse("lfs_manage_product_data", args=[product.pk])).content.decode()

    assert tab_url(product) not in content


def test_tab_is_served_under_manage(admin_client):
    """The shop includes the add-on's URLs only for the product page's price update, not for the tab."""
    product = make_product(BULK)

    response = admin_client.get(f"/manage/product/{product.pk}/tabs/bulk_prices/")

    assert 'id="bulk-prices-form"' in response.content.decode()
    assert admin_client.get(f"/bulk-prices/manage/product/{product.pk}/").status_code == 404


def test_tab_is_refused_without_the_right_to_manage_the_shop(client, db):
    product = make_product(BULK)
    client.force_login(get_user_model().objects.create_user("customer", "customer@example.com", "x"))

    response = client.post(tab_url(product), {"price_id": ["1"], "amount-1": "1", "price_absolute-1": "1"})

    assert response.status_code == 403
    assert not BulkPrice.objects.exists()


def test_tab_shows_the_stored_tiers(admin_client):
    product = make_product(BULK)
    BulkPrice.objects.create(product=product, amount=10, price_absolute=Decimal("8.5"), price_percentual=85)

    content = admin_client.get(tab_url(product)).content.decode()

    assert 'id="bulk-prices-form"' in content
    assert 'name="amount-1" value="10"' in content
    assert 'value="8.50"' in content


def test_saving_replaces_the_tiers(admin_client):
    product = make_product(BULK)
    BulkPrice.objects.create(product=product, amount=5, price_absolute=9, price_percentual=90)

    response = admin_client.post(
        tab_url(product),
        {
            "price_id": ["first", "2"],
            "amount-first": "1",
            "price_absolute-first": "10",
            "price_percentual-first": "100",
            "amount-2": "10,5",
            "price_absolute-2": "8,55",
            "price_percentual-2": "85,5",
        },
    )

    assert response["Location"] == tab_url(product)
    tiers = BulkPrice.objects.filter(product=product).values_list("amount", "price_absolute", "price_percentual")
    assert list(tiers) == [
        (Decimal(1), Decimal("10.00"), Decimal("100.00")),
        (Decimal("10.5"), Decimal("8.55"), Decimal("85.50")),
    ]


def test_saving_rounds_to_the_places_of_the_fields(admin_client):
    product = make_product(BULK)

    admin_client.post(
        tab_url(product),
        {
            "price_id": ["first"],
            "amount-first": "2,0000005",
            "price_absolute-first": "8,555",
            "price_percentual-first": "85,555",
        },
    )

    tier = BulkPrice.objects.get(product=product)
    assert (tier.amount, tier.price_absolute, tier.price_percentual) == (
        Decimal("2.000001"),
        Decimal("8.56"),
        Decimal("85.56"),
    )


@pytest.mark.parametrize("value", ["1e20", "NaN", "Infinity", "abc"])
def test_saving_takes_the_default_for_a_value_no_field_can_hold(admin_client, value):
    """Such a value made the save fail with an error instead of keeping the other tiers."""
    product = make_product(BULK)

    response = admin_client.post(
        tab_url(product),
        {"price_id": ["first"], "amount-first": value, "price_absolute-first": value, "price_percentual-first": value},
    )

    assert response.status_code == 302
    tier = BulkPrice.objects.get(product=product)
    assert (tier.amount, tier.price_absolute, tier.price_percentual) == (Decimal(1), Decimal(0), Decimal(0))


def test_calculator_uses_the_tier_for_the_amount(admin_client, rf):
    product = make_product(BULK)
    BulkPrice.objects.create(product=product, amount=1, price_absolute=10, price_percentual=100)
    BulkPrice.objects.create(product=product, amount=10, price_absolute=8.5, price_percentual=85)
    request = rf.get("/")

    assert product.get_price(request, amount=9) == Decimal("10.00")
    assert product.get_price(request, amount=10) == Decimal("8.50")


def test_saving_drops_a_repeated_amount_and_keeps_the_rest(admin_client):
    product = make_product(BULK)

    response = admin_client.post(
        tab_url(product),
        {
            "price_id": ["first", "2", "3"],
            "amount-first": "1",
            "price_absolute-first": "10",
            "amount-2": "10",
            "price_absolute-2": "9",
            "amount-3": "10",
            "price_absolute-3": "8",
        },
    )

    assert response.status_code == 302
    assert list(BulkPrice.objects.filter(product=product).values_list("amount", flat=True)) == [1.0, 10.0]


def test_saving_takes_the_default_for_a_percentage_too_large_after_rounding(admin_client):
    product = make_product(BULK)

    admin_client.post(
        tab_url(product),
        {"price_id": ["first"], "amount-first": "1", "price_absolute-first": "10", "price_percentual-first": "999,996"},
    )

    assert BulkPrice.objects.get(product=product).price_percentual == Decimal(0)


def test_tab_says_when_no_tiers_are_saved_yet(admin_client):
    """The tab pre-fills a base price row for a product without tiers; it must not look saved (Höhne, 28.11.2026)."""
    product = make_product(BULK)
    url = tab_url(product)

    assert "No price tiers saved yet" in admin_client.get(url).content.decode()

    BulkPrice.objects.create(product=product, amount=1, price_absolute=10)
    assert "No price tiers saved yet" not in admin_client.get(url).content.decode()
