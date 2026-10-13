import pytest

from reap.config.builtin import load_builtin
from reap.net import Http
from reap.pack.fetch import fetch_pack
from reap.pack.model import entry_from_source
from reap.pack.resolve import Resolver


@pytest.mark.live
@pytest.mark.parametrize("variant", ["standard", "dual-screen"])
def test_every_catalog_app_resolves_to_an_https_apk(tmp_path, variant):
    apps = load_builtin().defaults["apps"]
    http = Http()
    pack = fetch_pack(http, tmp_path, "latest", variant)
    resolver = Resolver(http)
    failures = []
    for key, spec in apps.items():
        entry = entry_from_source(key, spec["source"]) if "source" in spec else pack.by_id(str(spec["pack_id"]))
        if entry is None:
            failures.append(f"{key}: not in pack {pack.tag} ({variant})")
            continue
        try:
            resolution = resolver.resolve(entry, ("arm64-v8a", "armeabi-v7a"))
        except Exception as exc:
            failures.append(f"{key}: {exc}")
            continue
        if not resolution.url.startswith("https://") or not resolution.file_name.lower().endswith(".apk"):
            failures.append(f"{key}: odd result {resolution}")
    assert failures == []
