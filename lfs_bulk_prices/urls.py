"""URLs of the add-on for the product page; a shop includes them under a prefix such as ``bulk-prices/``.

The management tab needs no URL here: django-lfs serves it under ``manage/product/<id>/tabs/bulk_prices/``.
"""

from django.urls import path

from . import views

urlpatterns = [
    path("update-prices/<int:product_id>", views.update_prices, name="lfs_bulk_prices_update_prices"),
]
