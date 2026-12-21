"""The price tiers of a product."""

from decimal import Decimal

from django.db import models
from django.utils.translation import gettext_lazy as _
from lfs.catalog.models import Product


class BulkPrice(models.Model):
    """A price tier: from ``amount`` units on, one unit of the product costs ``price_absolute``.

    ``price_percentual`` is that price as a percentage of the first tier's price; the shop shows the discount from it.
    Like the money fields of LFS 2.0, the price has two decimal places, the percentage two, the amount six.
    """

    class Meta:
        ordering = ("amount",)
        unique_together = (
            ("product", "price_absolute"),
            ("product", "amount"),
        )

    product = models.ForeignKey(Product, verbose_name=_("Product"), on_delete=models.CASCADE)
    amount = models.DecimalField(_("Amount"), max_digits=15, decimal_places=6)
    price_absolute = models.DecimalField(_("Price absolute"), max_digits=12, decimal_places=2, default=Decimal("0.00"))
    price_percentual = models.DecimalField(
        _("Price percentual"), max_digits=5, decimal_places=2, default=Decimal("0.00")
    )
