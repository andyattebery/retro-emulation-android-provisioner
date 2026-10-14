import json
from urllib.parse import unquote

import pytest

from reap.errors import DeviceError
from reap.obtainium.link import SCRIPT, pack_link, send
from reap.pack.model import parse_pack
from tests.fakes import FakeDevice

APPS = [
    {"id": "487343354", "url": "https://buildbot.libretro.com/stable", "name": "RetroArch (AArch64)",
     "additionalSettings": json.dumps({"sortMethodChoice": "date"})},
    {"url": "https://github.com/x/no-id", "name": "No Id, which parse_pack skips"},
    {"id": "org.example", "url": "https://example.org/", "name": "It's \"quoted\"; ünicode $(x) & more"},
]
LINK = "obtainium://apps/%5B%5D"


def test_the_link_holds_every_entry_exactly_as_published():
    pack = parse_pack({"apps": APPS, "settings": {"buryNonInstalled": True}}, "v7.19.0", "standard")
    link = pack_link(pack.published)
    assert link.startswith("obtainium://apps/")
    assert json.loads(unquote(link[len("obtainium://apps/"):])) == APPS
    assert not set(link) & set("'\" ;&|<>$`\\\n")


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
