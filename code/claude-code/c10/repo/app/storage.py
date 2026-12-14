"""Save and load catalogs and stock levels as JSON."""

import json
import logging
from pathlib import Path

from app.catalog import Catalog, Product
from app.inventory import Inventory
from app.money import Money

logger = logging.getLogger(__name__)


def catalog_to_dict(catalog):
    return {
        "currency": catalog.currency,
        "products": [
            {
                "sku": p.sku,
                "name": p.name,
                "price_cents": p.price.cents,
                "tax_class": p.tax_class,
                "tags": p.tags,
            }
            for p in catalog.all()
        ],
    }


def catalog_from_dict(data):
    catalog = Catalog(data.get("currency", "USD"))
    for row in data["products"]:
        catalog.add(
            Product(
                row["sku"],
                row["name"],
                Money(row["price_cents"], catalog.currency),
                row.get("tax_class", "standard"),
                list(row.get("tags", [])),
            )
        )
    return catalog


def save_catalog(catalog, path):
    Path(path).write_text(
        json.dumps(catalog_to_dict(catalog), indent=2, ensure_ascii=False)
    )
    logger.info("saved %d products to %s", len(catalog), path)


def load_catalog(path):
    data = json.loads(Path(path).read_text())
    catalog = catalog_from_dict(data)
    logger.info("loaded %d products from %s", len(catalog), path)
    return catalog


def save_stock(inventory, path):
    rows = {sku: inventory.on_hand(sku) for sku in inventory.skus()}
    Path(path).write_text(json.dumps(rows, indent=2, sort_keys=True))


def load_stock(path):
    inventory = Inventory()
    for sku, qty in json.loads(Path(path).read_text()).items():
        inventory.set_stock(sku, int(qty))
    return inventory
