from app import storage


def test_roundtrip(tmp_path, catalog):
    p = tmp_path / "catalog.json"
    storage.save_catalog(catalog, p)
    again = storage.load_catalog(p)
    assert [x.sku for x in again.all()] == [x.sku for x in catalog.all()]
    assert again.get("BK-PY").price.cents == 2450
