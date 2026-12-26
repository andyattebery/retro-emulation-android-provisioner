"""A stand-in for your copy tool: a script `library.command` starts like the real one. It prints the parts of a made-up report
that its `--only` asks for, and writes down how it was started. Nothing here is a real library, device or tool."""

from __future__ import annotations

import json
import shlex
import sys
from pathlib import Path

from reap.appdata import Apps

CARD, INTERNAL = "/storage/1234-ABCD", "/storage/emulated/0"
GB = 10**9
_SCRIPT = '''
import json, os, sys
from pathlib import Path
here = Path(__file__).parent
with open(here / "calls.jsonl", "a") as calls:
    calls.write(json.dumps({"argv": sys.argv[1:], "serial": os.environ.get("ANDROID_SERIAL"), "stdin": sys.stdin.read()}) + "\\n")
answer = json.loads((here / "answer.json").read_text())
sys.stderr.write(answer["stderr"])
said = answer["stdout"]
if not isinstance(said, str):
    only = [sys.argv[i + 1] for i, word in enumerate(sys.argv) if word == "--only"]
    for part in ("transfers", "not_copied"):
        if part in said and answer["only"]:
            said[part] = [each for each in said[part] if each["kind"] in only]
    if answer["fill"] and "transfers" in said:  # what the test left out is in the library as empty folders: every system has an answer
        roots = {name: each["root"] for name, each in said["storages"].items()}
        media = sys.argv[sys.argv.index("--esde-dir") + 1] if "--esde-dir" in sys.argv else "internal"
        answered = [(each["kind"], each["system"]) for part in ("transfers", "not_copied") for each in said[part]]
        for kind in only:
            for system in sys.argv[4].split(","):
                if (kind, system) not in answered:
                    on = media if kind == "media" else "sd" if "sd" in roots else "internal"
                    above = {"bios": "BIOS", "roms": "ROMs", "media": "ES-DE/downloaded_media"}[kind]
                    folder = system if kind == "bios" else answer["folders"][system]
                    empty = {"kind": kind, "system": system, "storage": on, "to": f"{roots[on]}/{above}/{folder}", "files": 0,
                             "bytes": 0, "send": {"files": 0, "bytes": 0}}
                    extra = {"bios": {"names": {}}, "roms": {"variant": "best", "variants": {"best": 0}}, "media": {}}[kind]
                    said["transfers"].append({**empty, **extra})
    said = json.dumps(said)
sys.stdout.write(said)
sys.exit(answer["exit"])
'''


class FakeLibrary:
    """`command` goes in a config. `answers` sets what it says: a report or a refusal as the tool prints it, or bare text. A report
    gets an empty folder for each system asked about that it leaves out, unless `fill` is off; with `only` off, the kinds not asked about stay in."""

    def __init__(self, folder: Path):
        self.folder = folder / "copy tool"  # a space, as a real path may have
        self.folder.mkdir(parents=True)
        script = self.folder / "tool.py"
        script.write_text(_SCRIPT, encoding="utf-8")
        self.command = shlex.join([Path(sys.executable).as_posix(), script.as_posix()])
        self.answers(report())

    def answers(self, stdout, exit: int = 0, stderr: str = "", fill: bool = True, only: bool = True) -> None:
        said = json.dumps({"stdout": stdout, "exit": exit, "stderr": stderr, "fill": fill, "only": only, "folders": Apps().folders()})
        (self.folder / "answer.json").write_text(said, encoding="utf-8")

    @property
    def calls(self) -> list[dict]:
        log = self.folder / "calls.jsonl"
        return [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []


def report(*transfers: dict, not_copied=(), serial="FAKE1", card=402 * GB, internal=105 * GB, macos_files=0) -> dict:
    """A report on a device with a card (`card=None`: without one), each storage keeping 10 GB."""
    storages = {"internal": {"root": INTERNAL, "free": internal, "keep_free": 10 * GB}}
    if card is not None:
        storages["sd"] = {"root": CARD, "free": card, "keep_free": 10 * GB}
    return {
        "format": 1, "device": {"serial": serial, "model": "TestThor"}, "storages": storages, "transfers": list(transfers),
        "not_copied": [{"kind": kind, "system": system, "reason": reason} for kind, system, reason in not_copied],
        "macos_files": macos_files,
    }


def _transfer(kind, system, to, held, send) -> dict:
    left = held if send is None else send
    return {"kind": kind, "system": system, "storage": "sd" if to.startswith(CARD) else "internal", "to": to,
            "files": 3, "bytes": held, "send": {"files": 3 if left else 0, "bytes": left}}


def games(system, folder, held, send=None, root=f"{CARD}/ROMs") -> dict:
    """One system's games, `held` bytes in the library, `send` of them (all, unless given) still to copy."""
    return {**_transfer("roms", system, f"{root}/{folder}", held, send), "variant": "best", "variants": {"best": held, "tiny": None}}


def files(system, held, send=None, root=f"{CARD}/BIOS") -> dict:
    return {**_transfer("bios", system, f"{root}/{system}", held, send), "names": {"sub/a.bin": held}}


def artwork(folder, system, held, send=None, root=f"{INTERNAL}/ES-DE/downloaded_media") -> dict:
    return _transfer("media", system, f"{root}/{folder}", held, send)


def refusal(message, why="refused") -> dict:
    return {"format": 1, "refused": {"why": why, "message": message}}
