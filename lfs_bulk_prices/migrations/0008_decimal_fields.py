"""Turns the float amounts, prices and percentages of the tiers into Decimal fields, after checking that every value
fits (see ``lfs.core.decimal_migration``)."""

from decimal import Decimal

from django.db import migrations, models

from lfs.core.decimal_migration import check_values_fit


class Migration(migrations.Migration):
    dependencies = [
        ("lfs_bulk_prices", "0007_auto_20151125_0801"),
    ]

    operations = [
        migrations.RunPython(
            check_values_fit(
                "lfs_bulk_prices",
                {"bulkprice": {"amount": (15, 6), "price_absolute": (12, 2), "price_percentual": (5, 2)}},
            ),
            migrations.RunPython.noop,
        ),
        migrations.AlterField(
            model_name="bulkprice",
            name="amount",
            field=models.DecimalField(decimal_places=6, max_digits=15, verbose_name="Amount"),
        ),
        migrations.AlterField(
            model_name="bulkprice",
            name="price_absolute",
            field=models.DecimalField(
                decimal_places=2, default=Decimal("0.00"), max_digits=12, verbose_name="Price absolute"
            ),
        ),
        migrations.AlterField(
            model_name="bulkprice",
            name="price_percentual",
            field=models.DecimalField(
                decimal_places=2, default=Decimal("0.00"), max_digits=5, verbose_name="Price percentual"
            ),
        ),
    ]
