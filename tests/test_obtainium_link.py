import json
from urllib.parse import parse_qs, urlsplit

import pytest

from reap.errors import DeviceError
from reap.obtainium.link import LIMIT, SCRIPT, LinkTooLong, pack_links, send
from reap.pack.model import parse_pack
from tests.fakes import FakeDevice

APPS = [
    {"id": "487343354", "url": "https://buildbot.libretro.com/stable", "name": "RetroArch (AArch64)",
     "additionalSettings": json.dumps({"sortMethodChoice": "date"})},
    {"url": "https://github.com/x/no-id", "name": "No Id, which parse_pack skips"},
    {"id": "org.example", "url": "https://example.org/", "name": "It's \"quoted\"; ünicode $(x) & more"},
    {"id": "org.signs", "url": "https://example.org/a/../b/./c?q=1&r=2#part", "name": "100% %41 a+b=c \x7f",
     "additionalSettings": json.dumps({"apkFilterRegEx": r"^v?[\d.]+(-\w{2,})?\.apk$"})},
]
LINK = "obtainium://apps/?url=[]"


def apps_in(link):
    """What Obtainium reads in the link: the JSON in its `url` query parameter."""
    parts = urlsplit(link)
    assert (parts.scheme, parts.netloc, parts.fragment) == ("obtainium", "apps", "")
    (data,) = parse_qs(parts.query, strict_parsing=True)["url"]
    return json.loads(data)


def entries(count):
    """Entries like the pack's own in length, each with its own id: most of one is `additionalSettings`, JSON inside JSON."""
    settings = json.dumps({f"aSettingOfTheUsualLength{n}": False for n in range(27)})
    return [{"id": f"org.example.app{n}", "additionalSettings": settings} for n in range(count)]


def test_the_link_holds_every_entry_exactly_as_published():
    pack = parse_pack({"apps": APPS, "settings": {"buryNonInstalled": True}}, "v7.19.0")
    (part,) = pack_links(pack.published)
    link = part.link
    assert apps_in(link) == APPS == list(part.entries)
    assert link.isascii() and link.isprintable() and "'" not in link  # it goes inside single quotes, on one line


def test_a_pack_of_a_hundred_entries_is_one_link():
    apps = entries(100)
    (part,) = pack_links(apps)
    assert apps_in(part.link) == apps


def test_a_pack_too_long_for_one_link_goes_in_as_few_as_hold_it():
    apps = entries(300)
    parts = pack_links(apps)
    links = [part.link for part in parts]
    assert [app for link in links for app in apps_in(link)] == apps
    assert all(list(part.entries) == apps_in(part.link) for part in parts)
    assert all(len(link) <= LIMIT for link in links)
    for link, following in zip(links, links[1:]):  # none had room for the entry the next one starts with
        assert len(pack_links([*apps_in(link), apps_in(following)[0]])) == 2


def test_an_entry_too_long_for_any_link_is_refused_by_name():
    long = {"id": "org.example.long", "name": "Long App", "about": "x" * LIMIT}
    with pytest.raises(LinkTooLong, match="Long App"):
        pack_links([*entries(2), long])


def device(am_start):
    dev = FakeDevice()
    dev.on("mkdir -p", lambda c: "")
    dev.on("rm -f", lambda c: "")
    dev.on("sh ", am_start)
    return dev


def test_send_runs_a_staged_script_then_deletes_it():
    dev = device(lambda c: "Starting: Intent { act=android.intent.action.VIEW }\n")
    assert send(dev, LINK) is None
    assert dev.pushed[SCRIPT] == f"am start -a android.intent.action.VIEW -d '{LINK}' 2>&1\n".encode()
    assert dev.commands == ["mkdir -p /data/local/tmp/reap", f"sh {SCRIPT}", f"rm -f {SCRIPT}"]


@pytest.mark.parametrize("output, error", [
    # Obtainium already open (check 6, the Nova, 2026-10-13): exit 0, and the link is delivered anyway.
    ("Starting: Intent { ... }\nActivity not started, its current task has been brought to the front\n", None),
    ("Starting: Intent { ... }\nError: Activity not started, unable to resolve Intent { ... }\n",
     "Error: Activity not started, unable to resolve Intent { ... }"),
], ids=["brought-to-front", "error"])
def test_only_an_error_line_means_not_sent(output, error):
    assert send(device(lambda c: output), LINK) == error


def test_the_script_is_deleted_when_running_it_fails():
    def fails(command):
        raise DeviceError(f"FAKE1: `{command}` failed: exit 1")

    dev = device(fails)
    with pytest.raises(DeviceError):
        send(dev, LINK)
    assert dev.commands[-1] == f"rm -f {SCRIPT}"
