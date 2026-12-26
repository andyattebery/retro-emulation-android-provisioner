import os

import pytest


@pytest.fixture(autouse=True)
def no_waits(monkeypatch):
    """The settings step's waits (closing and first-launching an app) and the import's, for the tap, take no time in tests."""
    monkeypatch.setattr("reap.settings.step.sleep", lambda seconds: None)
    monkeypatch.setattr("reap.obtainium.step.sleep", lambda seconds: None)


def pytest_collection_modifyitems(config, items):
    if os.environ.get("REAP_LIVE") == "1":
        return
    skip = pytest.mark.skip(reason="live test; set REAP_LIVE=1 to run")
    for item in items:
        if "live" in item.keywords:
            item.add_marker(skip)
