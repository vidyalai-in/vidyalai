from _helpers import make_catalog


def test_search_case_insensitive_name():
    cat = make_catalog()
    assert [p.sku for p in cat.search("Notebook")] == ["NB-A5"]
    assert [p.sku for p in cat.search("notebook")] == ["NB-A5"]


def test_search_case_insensitive_tag():
    cat = make_catalog()
    assert [p.sku for p in cat.search("OFFICE")] == ["NB-A5", "PEN-01"]
