import logging

import pytest

from app import storage


def test_missing_file_raises_named_error(tmp_path, caplog):
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="shopbill")
    path = tmp_path / "nope.json"
    with pytest.raises(Exception) as e:
        storage.load_catalog(path)
    assert type(e.value).__name__ == "CatalogFileNotFoundError"
    assert "nope.json" in str(e.value)
    assert [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_existing_file_still_loads(tmp_path):
    from _helpers import make_catalog
    p = tmp_path / "c.json"
    storage.save_catalog(make_catalog(), p)
    assert len(storage.load_catalog(p)) == 4
